import argparse
import re
import sys
from typing import Any

import pandas as pd


def parse_price(value: Any) -> float:
    """Convertit une valeur de prix (nombre ou texte) en float."""
    if pd.isna(value):
        return float("nan")

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if not text:
        return float("nan")

    # Garde uniquement les chiffres, separateurs et signe negatif.
    text = re.sub(r"[^0-9,.\-]", "", text)

    # Gere les formats "1 234,56" ou "1,234.56" ou "1234,56".
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return float("nan")


def find_best_price(
    excel_path: str, sheet_name: str | int | None = 0, price_column: str | None = None
) -> tuple[float, int, dict[str, Any]]:
    df = pd.read_excel(excel_path, sheet_name=sheet_name)
    if isinstance(df, dict):
        if not df:
            raise ValueError("Le fichier Excel ne contient aucune feuille.")
        df = next(iter(df.values()))

    if df.empty:
        raise ValueError("Le fichier Excel est vide.")

    if price_column is None:
        # Essaie de trouver une colonne typique de prix.
        candidates = ["prix", "price", "tarif", "montant", "cout", "cost"]
        lower_map = {str(col).lower(): col for col in df.columns}
        found = None
        for c in candidates:
            if c in lower_map:
                found = lower_map[c]
                break
        if found is None:
            raise ValueError(
                "Aucune colonne de prix detectee. Utilise --column pour specifier la colonne."
            )
        price_column = str(found)

    if price_column not in df.columns:
        raise ValueError(f"Colonne introuvable: {price_column}")

    parsed_prices = df[price_column].apply(parse_price)
    valid = parsed_prices.dropna()

    if valid.empty:
        raise ValueError("Aucun prix valide trouve dans la colonne selectionnee.")

    best_idx = valid.idxmin()
    best_price = float(valid.loc[best_idx])
    best_row = df.loc[best_idx].to_dict()
    # +2 pour compenser l'index 0 + ligne d'en-tete Excel
    excel_row_number = int(best_idx) + 2
    return best_price, excel_row_number, best_row


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare les prix d'un fichier Excel et retourne le plus bas."
    )
    parser.add_argument("excel_file", help="Chemin vers le fichier Excel (.xlsx, .xls)")
    parser.add_argument(
        "--sheet",
        default="0",
        help="Nom ou index de la feuille (ex: Feuil1 ou 0). Defaut: premiere feuille.",
    )
    parser.add_argument(
        "--column",
        default=None,
        help="Nom exact de la colonne de prix (ex: Prix).",
    )

    args = parser.parse_args()

    sheet: str | int | None = args.sheet
    if isinstance(sheet, str) and sheet.isdigit():
        sheet = int(sheet)

    try:
        best_price, excel_row, row_data = find_best_price(
            args.excel_file, sheet_name=sheet, price_column=args.column
        )
    except Exception as exc:
        print(f"Erreur: {exc}", file=sys.stderr)
        sys.exit(1)

    print("Meilleur prix trouve:")
    print(f"- Prix: {best_price}")
    print(f"- Ligne Excel: {excel_row}")
    print(f"- Donnees de la ligne: {row_data}")


if __name__ == "__main__":
    main()
