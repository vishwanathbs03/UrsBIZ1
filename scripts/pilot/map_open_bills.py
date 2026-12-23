"""Map a CSV accounting export to the existing OPEN_BILLS preview template."""
import argparse
import csv
import io
from pathlib import Path
import re

ALIASES = {
    "invoice_id":("invoice_id","invoice number","invoice no","bill number"),
    "buyer_alias":("buyer_alias","customer name","party name","buyer name"),
    "invoice_date":("invoice_date","invoice date","bill date"),
    "due_date":("due_date","due date","payment due date"),
    "gross_inr":("gross_inr","invoice total","gross amount","bill amount"),
    "buyer_id":("buyer_id","customer code","party code"),
}
def normalized(header):
    return re.sub(r"[\W_]+"," ",header.casefold()).strip()
def convert(stream):
    reader=csv.reader(stream,strict=True)
    headers=next(reader,[])
    columns={}
    for target,aliases in ALIASES.items():
        matches=[i for i,header in enumerate(headers) if normalized(header) in set(map(normalized,aliases))]
        if len(matches)==1:
            columns[target]=matches[0]
        elif matches or target!="buyer_id":
            raise ValueError("Supply exactly one column for "+target)
    result=io.StringIO(newline="")
    writer=csv.writer(result)
    writer.writerow(columns)
    count=0
    for line, row in enumerate(reader,2):
        if not row:continue
        if len(row)!=len(headers):raise ValueError(f"Column count changed on row {line}")
        values=[row[i] for i in columns.values()]
        if any(v.lstrip().startswith(("=","+","-","@")) or any(c in v for c in "\r\n\t") for v in values):
            raise ValueError(f"Unexpected formula or control character on row {line}")
        writer.writerow(values)
        count+=1
    if not count:raise ValueError("The export has no records")
    return result.getvalue(),count
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    try:
        if args.source.stat().st_size>10*1024*1024:raise ValueError("Export exceeds 10 MiB")
        with args.source.open(encoding="utf-8-sig",newline="") as stream:
            mapped,count=convert(stream)
        with args.output.open("x",encoding="utf-8",newline="") as output:
            output.write(mapped)
        print(f"Mapped {count} rows. Review the dated amounts in the Open Bills import preview.")
    except (ValueError,OSError,csv.Error) as exc:cli.exit(2,str(exc)+"\n")
