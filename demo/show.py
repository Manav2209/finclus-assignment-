def show(title, record):
    print(f"== {title}")
    print(f"outcome : {record['outcome']}")
    print(f"band    : {record['band']}")
    print(f"reason  : {record['reason']}")
    print("gates   :")
    for g in record["gates"]:
        why = "; ".join(g["reasons"]) if g["reasons"] else ""
        print(f"  {g['gate_id']} {g['status']:<14} {why}")
    n = record["numbers"]
    if n.get("el_inr") is not None:
        print(f"numbers : EL Rs {n['el_inr']:.0f}  interest Rs {n['interest_inr']:.0f}  "
              f"covers EL: {n['price_covers_el']}")
    h = record["halt"]
    print(f"halt    : p={h['p_undetected']}  crossover={h['crossover']:.4f}  tripped={h['tripped']}")
    for c in record["conflicts"]:
        print(f"conflict: {c['field']}  {c['fact_a'].get('doc_id')} ({c['fact_a'].get('as_of')}) vs "
              f"{c['fact_b'].get('doc_id')} ({c['fact_b'].get('as_of')})  rule={c['rule_id']}")
    missing = [r for r in record["receipts"] if r["state"] != "performed"]
    for r in missing:
        print(f"receipt : {r['check_id']} {r['state']} ({r['reason']})")
    counts = {}
    for c in record["checks"]:
        counts[c["result"]] = counts.get(c["result"], 0) + 1
    print(f"checks  : {len(record['checks'])} rows  clear={counts.get('clear', 0)} "
          f"adverse={counts.get('adverse', 0)} open={counts.get('open', 0)}")
    for c in record["checks"]:
        if c["result"] != "clear":
            print(f"  {c['check_id']:<28} {c['state']:<15} {c['result']:<8} {c['reason']}")
    print(f"tranche_released={record['tranche_released']}  signed_by={record['signed_by']}  "
          f"model_versions_consulted={record['model_versions_consulted']}")
    print(f"agents  : {[e['agent'] for e in record['ledger'] if e['event'] == 'agent_finished']}")
    print(f"decision_hash: {record['decision_hash']}")
    print()
