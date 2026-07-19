import pandas as pd


def generate_excel_report(output_path: str, df: pd.DataFrame, kpis: list[dict]):
    with pd.ExcelWriter(output_path, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Data", index=False)

        kpi_df = pd.DataFrame(kpis)
        kpi_df.to_excel(writer, sheet_name="Summary", index=False)

        workbook = writer.book
        header_fmt = workbook.add_format({"bold": True, "bg_color": "#0D9488", "font_color": "white"})

        for sheet_name, frame in [("Data", df), ("Summary", kpi_df)]:
            ws = writer.sheets[sheet_name]
            for col_idx, col in enumerate(frame.columns):
                ws.write(0, col_idx, col, header_fmt)
                ws.set_column(col_idx, col_idx, max(12, len(str(col)) + 2))

    return output_path
