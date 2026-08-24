import pandas as pd

def read_excel_to_list_of_dicts(file_path, sheet_name):
    df = pd.read_excel(
        file_path,
        sheet_name=sheet_name
    )

    books = df.to_dict(orient="records")
    return books