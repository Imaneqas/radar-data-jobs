import argparse
import sys
from pathlib import Path

import httpx

from radar.chargement import (
    DEFAULT_DB,
    connect,
    read_config,
    save_failure,
    save_success,
    transform,
)
from radar.collecte import SOURCES, CollectionError
from radar.extraction import echantillon, evaluation
from radar.publication import PUBLIC_DB, NothingToPublish, publish


def collect_all(connection, sources: list[str], client: httpx.Client) -> list[str]:
    """Collects each source independently and returns the ones that failed."""
    queries = read_config("recherches")
    failed = []
    for source in sources:
        print(f"{source} : collecte en cours...")
        try:
            result = SOURCES[source](queries[source], client)
        except CollectionError as error:
            save_failure(connection, source, str(error))
            print(f"{source} : ECHEC, aucune offre modifiée. {error}", file=sys.stderr)
            failed.append(source)
            continue
        save_success(connection, source, result)
        note = "" if result.complete else " (incomplète : aucune offre ne sera fermée)"
        print(f"{source} : {len(result.offers)} annonces lues{note}")
    return failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="fichier DuckDB")
    commands = parser.add_subparsers(dest="command", required=True)
    collecte = commands.add_parser("collecte", help="collecte puis met à jour les tables")
    collecte.add_argument("--source", choices=sorted(SOURCES), help="toutes par défaut")
    commands.add_parser("transforme", help="reconstruit les tables sans appel réseau")
    commands.add_parser("echantillon", help="tire les offres à annoter, une seule fois")
    commands.add_parser("evaluation", help="calcule les scores une fois l'annotation finie")
    commands.add_parser("publie", help="exporte les seuls chiffres agrégés vers publication/")
    args = parser.parse_args(argv)

    if args.command == "publie":
        try:
            counts = publish(args.db)
        except NothingToPublish as error:
            print(f"Rien n'est exporté : {error}", file=sys.stderr)
            return 1
        print(f"{PUBLIC_DB} : {counts}")
        return 0

    if args.command == "evaluation":
        try:
            print(evaluation.write_report())
        except (FileNotFoundError, evaluation.UnfinishedAnnotation) as error:
            print(f"Pas de score : {error}", file=sys.stderr)
            return 1
        return 0

    failed: list[str] = []
    connection = connect(args.db)
    try:
        if args.command == "echantillon":
            try:
                print(f"{echantillon.create(connection)} offres prêtes à annoter")
            except (FileExistsError, ValueError) as error:
                print(error, file=sys.stderr)
                return 1
            return 0
        if args.command == "collecte":
            sources = [args.source] if args.source else list(SOURCES)
            with httpx.Client(timeout=20, headers={"User-Agent": "radar-data-jobs"}) as client:
                failed = collect_all(connection, sources, client)
        transform(connection)
        kept = connection.execute("SELECT count(*) FROM offre WHERE NOT disparue").fetchone()[0]
        print(f"Offres data et IA actives dans la base : {kept}")
    finally:
        connection.close()
    return 1 if failed else 0
