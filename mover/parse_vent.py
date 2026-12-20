import sys, csv
csv.field_size_limit(10**7)
PEEP={'UC ANE R VENT PEEP'}
PIP={'UC ANE R VENT PIP OBSERVED'}
VT={'UC ANE R VENT TIDAL VOLUME OBSERVED'}
w=csv.writer(sys.stdout); w.writerow(['or_case_id','log_id','item','recorded_time','value'])
kept=0; seen=0
for line in sys.stdin:
    seen+=1
    try: parts=next(csv.reader([line]))
    except Exception: continue
    if len(parts)<24: continue
    if parts[21]!='INTRA-OP': continue
    mn=parts[19]
    if mn in PEEP: it='peep'
    elif mn in PIP: it='pip'
    elif mn in VT: it='vt'
    else: continue
    w.writerow([parts[0],parts[1],it,parts[22],parts[23]]); kept+=1
sys.stderr.write(f"DONE scanned {seen:,} kept {kept:,}\n")
