#!/usr/bin/env python3

import sys
# schemas.py must define a `schemas` dictionary describing record layouts.
# Not included in this repository due to sensitive/proprietary definitions.
from schemas import schemas

# -----------------------
# Utility helpers
# -----------------------

def read_uint(b):
    return int.from_bytes(b, "big", signed=False)

def read_text(b):
    # strip trailing nulls / spaces
    try:
        return b.rstrip(b"\x00").decode("ascii", errors="replace")
    except Exception:
        return b.hex()

# -----------------------
# Define schemas
# Each schema is a list of (field_name, size_in_bytes).
# The list **includes** a fixed control block at the beginning (so the total length is sum of sizes)
# -----------------------

# -----------------------
# Binary parsing logic
# -----------------------
def schema_total_bytes(schema):
    return sum(size for _, size, _ in schema)

def parse_record_bytes(schema, data):
    pos = 0
    out = ""

    for size, width in schema:
        chunk = data[pos:pos + size]
        pos += size

        # campos vazios (segurança)
        if size == 0:
            continue

        # valor numérico bruto
        value = read_uint(chunk)

        if width > 0:
            # out += f"{name}, {value:0{width}d}"
            out += f"{value:0{width}d}"
        else:
            out += str(value)
     
    return out

def parse_file(path):
    records = []

    with open(path, "rb") as f:
        header = f.read(220)
        if len(header) < 220:
            raise ValueError("File too short - cannot read 220-byte header")
        offset = 220

        while True:
            # read fixed control block to identify record type (first byte)
            first_byte_registro = f.read(20)
            if not first_byte_registro:
                break  # EOF
            if len(first_byte_registro) < 20:
                print("Truncated control block at offset", offset)
                break
            tipo = first_byte_registro[0]

            # --- EOF / trailer marker ---
            if tipo == 0:
                print(f"[INFO] End-of-file marker (0) found at offset {offset}")
                break

            # --- Unknown record type ---
            if tipo not in schemas:
                print(f"[WARN] Unknown tipo_registro={tipo} at offset {offset} – stopping parse.")
                break

            schema = schemas[tipo]
            total = schema_total_bytes(schema)
            remaining = total - 20

            if remaining < 0:
                raise ValueError(f"Schema for tipo {tipo} has total less than 20 bytes")
            body = b""
            if remaining:
                body = f.read(remaining)
                if len(body) < remaining:
                    print("Truncated record body at offset", offset)
                    break

            full = first_byte_registro + body
            parsed = parse_record_bytes(schema, full)
            records.append(parsed)
            offset += total

    return records

# -----------------------
# CLI
# -----------------------
from pathlib import Path
import sys

def main():

    while True:
        user_input = input("Enter the input folder path: ").strip()
        folder_input = Path(user_input)

        if folder_input.is_dir():
            break

        print("Invalid folder. Please enter a valid directory.")

    while True:
        user_input = input("Enter the output folder path: ").strip()
        folder_output = Path(user_input)

        if folder_output.is_dir():
            break

        print("Invalid folder. Please enter a valid directory.")

    if not folder_input.is_dir():
        print("Provided path is not a directory")
        sys.exit(1)

    for file_path in folder_input.glob("*.BIN"):  # process only .BIN files
        partition_key = file_path.stem.split("_")[6]
        print(f"Processing: {file_path.name}")

        recs = parse_file(str(file_path))

        output_name = f"{file_path.stem}_processed.txt"

        output_dir = folder_output / partition_key
        output_dir.mkdir(parents=True, exist_ok=True)

        output_path = output_dir / output_name

        print(output_path)

        with open(output_path, "w", encoding="utf-8") as f:
            for record in recs:
                f.write(record + "\n")

        print(f"Saved: {output_path}")

if __name__ == "__main__":
    main()