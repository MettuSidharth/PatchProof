import argparse,json
from pathlib import Path
from .benchmark import scenarios,run_case,run_benchmark

def main(argv=None):
    p=argparse.ArgumentParser(description="Explain test impact on bundled Python software changes.")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("scenarios")
    c=sub.add_parser("demo");c.add_argument("--case",choices=[x["id"] for x in scenarios()],default="garden-offset");c.add_argument("--json",action="store_true")
    b=sub.add_parser("benchmark");b.add_argument("--report",type=Path)
    args=p.parse_args(argv)
    if args.command=="scenarios":
        for row in scenarios():print(row["id"]," - ",row["title"])
    elif args.command=="demo":
        row=run_case(args.case)
        if args.json:print(json.dumps(row,indent=2));return
        print(row["title"]);print("Changed:",", ".join(row["decision"]["changed"]))
        print("Actual full-suite failures:",", ".join(row["full"]["failed"]))
        for k in ("naive","conservative"):
            d=row[k];print(k,":",d["detected"],"/",len(row["full"]["failed"]),"failures caught;",d["selected_modules"],"modules selected")
        for test,reason in row["decision"]["reasons"].items():print("  ",test," -> ".join(reason["path"]),reason["kind"])
    else:
        report=run_benchmark()
        for key in ("development","holdout","limitation_probe","overall"):
            s=report[key];print(f"{key}: {s['cases']} scenarios; {s['oracle_failure_modules']} failing test modules across {s['full_test_modules']} full-suite modules")
            for mode in ("naive","conservative"):
                d=s[mode];print(f"  {mode}: {d['detected']}/{s['oracle_failure_modules']} failures caught ({d['recall']:.1%}), selected {d['selected_modules']}, module reduction {d['module_reduction']:.1%}, observed wall {d['wall_ms']:.1f} ms vs full {s['full_wall_ms']:.1f} ms")
        if args.report:
            args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
