"""Agent C: data analysis through parameterised aggregations only (no eval)."""
import argparse
import operator

import pandas as pd

from runtime import Agent, save_trace

OPS = {">": operator.gt, "<": operator.lt, ">=": operator.ge,
       "<=": operator.le, "==": operator.eq}
HOW = ("sum", "mean", "count", "max")
PROMPT = ("You are a data analyst. Call schema before any other tool. Use only the "
          "numbers the tools return.")
GOAL = """Answer three questions, then save them with write_findings.
Q1: Among orders in year 2025, which region has the highest total revenue, and how much?
Q2: Among orders with more than 5 units, which category has the highest mean revenue, and what is it?
Q3: Among orders with a discount above 0.15, which channel has the most orders, and how many?
Write exactly one line per question in the form 'Q1: <name> - <number>'."""


def make_tools(csv_path="sales.csv", findings="findings.md"):
    df = pd.read_csv(csv_path)

    def mask(column, op, value):
        if column not in df.columns or op not in OPS:
            raise ValueError("invalid filter: check column name and operator")
        if pd.api.types.is_numeric_dtype(df[column]):
            value = float(value)
        elif op != "==":
            raise ValueError("text columns support only ==")
        return OPS[op](df[column], value)

    def schema():
        cols = ", ".join(f"{c}:{df[c].dtype}" for c in df.columns)
        return f"{len(df)} rows; {cols}"

    def aggregate(group_by, column, how="sum", top=5,
                  filter_column="", filter_op="", filter_value=""):
        if group_by not in df.columns or column not in df.columns:
            return "unknown column"
        if how not in HOW:
            return "unsupported aggregation"
        data = df[mask(filter_column, filter_op, filter_value)] if filter_column else df
        if how != "count" and not pd.api.types.is_numeric_dtype(df[column]):
            return "column must be numeric for this aggregation"
        out = getattr(data.groupby(group_by)[column], how)()
        return out.sort_values(ascending=False).head(max(1, min(int(top), 20))).round(2).to_string()

    def filter_count(column, op, value):
        return f"{int(mask(column, op, value).sum())} rows match {column} {op} {value}"

    def write_findings(text):
        with open(findings, "w", encoding="utf-8") as fh:
            fh.write("# Findings\n\n" + text.strip() + "\n")
        return "findings written"

    return {
        "schema": {"fn": schema, "args": [], "desc": "Row count, column names and dtypes."},
        "aggregate": {"fn": aggregate, "args": ["group_by", "column"],
                      "optional": ["how", "top", "filter_column", "filter_op", "filter_value"],
                      "example": {"group_by": "region", "column": "revenue", "how": "sum",
                                  "filter_column": "units", "filter_op": ">", "filter_value": 2},
                      "desc": "Grouped sum/mean/count/max, top N, with one optional row filter "
                              "(ops > < >= <= ==)."},
        "filter_count": {"fn": filter_count, "args": ["column", "op", "value"],
                         "example": {"column": "units", "op": ">", "value": 5},
                         "desc": "Count rows matching a comparison."},
        "write_findings": {"fn": write_findings, "args": ["text"],
                           "example": {"text": "Q1: ...\nQ2: ...\nQ3: ..."},
                           "desc": "Save the answers to findings.md."},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", default="traces/data.json")
    a = ap.parse_args()
    res = Agent(make_tools(), PROMPT).run(GOAL)
    save_trace(res, a.trace)
    print(res["stop"], res["answer"])
    if res["stop"] == "api_error":
        raise SystemExit(1)
