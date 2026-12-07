"""Tabulate a fresh TIGER replication.json with case-level rank pairs."""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

def summarize(examples):
    buckets = ["Rank 1","Ranks 2–3","Ranks 4–5","Ranks 6–10","Not in top 10"]
    groups = {label:Counter() for label in buckets}
    fixed = lost = 0
    for example in examples:
        before = example["original_rank"]
        after = example["new_rank"]
        if before is not None and (not isinstance(before,int) or not 1<=before<=10):
            raise ValueError("original rank must be 1..10 or null")
        if after is not None and (not isinstance(after,int) or after<1):
            raise ValueError("new rank must be positive or null")
        old = math.inf if before is None else before
        new = math.inf if after is None else after
        label = next(b for b,cutoff in zip(buckets,[1,3,5,10,math.inf]) if old<=cutoff)
        c=groups[label]
        c["n"]+=1
        c["improved" if new<old else "worsened" if new>old else "unchanged"]+=1
        c["top1"]+=int(new==1)
        fixed+=int(new==1 and old!=1)
        lost+=int(old==1 and new!=1)
    return groups,fixed,lost

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path,help="New CSV path")
    args=parser.parse_args()
    examples=json.loads(args.input.read_text())["examples"]
    if len(examples)!=2687:
        raise ValueError(f"Expected full TIGER benchmark, found {len(examples)} rows")
    groups,fixed,lost=summarize(examples)
    with args.output.open("x",newline="") as f:
        w=csv.writer(f)
        w.writerow(["original_rank","n","improved","unchanged","worsened","top1_after"])
        for label,c in groups.items():
            w.writerow([label,c["n"],c["improved"],c["unchanged"],c["worsened"],f"{100*c['top1']/c['n']:.1f}%" if c["n"] else ""])
    print(f"Top-1: {fixed} fixed, {lost} lost, {fixed-lost:+d} net")
