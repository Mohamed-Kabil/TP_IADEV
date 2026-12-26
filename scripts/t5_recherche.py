"""T5 : afficher les passages retrouvés, sans appeler le modèle de langage."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.retrieve import Retriever  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("tp", nargs="?", help="filtre facultatif, par exemple TP7")
    args = parser.parse_args()
    hits = Retriever().search(args.question, tp=args.tp)
    if not hits:
        print("Aucun passage trouvé pour ce filtre.")
    for rang, hit in enumerate(hits, 1):
        print(f"{rang}. {hit.score:.4f} | {hit.tp} | {hit.source} | {hit.section}")
        print(hit.texte)
        print()


if __name__ == "__main__":
    main()
