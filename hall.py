def configure_halls():
    halls = {}
    n = int(input("Number of halls: "))

    for _ in range(n):
        name = input("Hall name: ")
        rows = int(input("Number of rows: "))
        row_data = []

        for r in range(1, rows + 1):
            benches = int(input(f"Row {r} benches: "))
            row_data.append(benches)

        halls[name] = row_data

    return halls
