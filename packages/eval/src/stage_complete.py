"""Stage 7 completion run (user option A, 2026-11-14): the examples go end to end in one run, twice.

Stage 7 has no per-stage user review: the stage-7 approval covers the whole chain, and the settings are the ones that passed
stages 1-6. Each stage is an ordinary ``stage_run`` sub-run (own run name, own cash cap, per-unit resume where the stage has
it), so accounting, caps and dry runs stay the runner's. Order per pass: extract (records without a given extract) -> place
-> write -> ground -> store (fresh DB) -> read (questions against the stored knowledge). The driver stops at the first
sub-run that does not complete and writes ``stage7-summary.json`` comparing the passes.
"""
import argparse, copy, json
from pathlib import Path

from safety import STATE_HOME, Stop, load, save

STAGES = ('extract', 'place', 'write', 'ground', 'store', 'read')
REPORT = {'extract': 'stage1-extract-%s.json', 'place': 'stage2-place-%s.json', 'write': 'stage4-write-%s.json',
          'ground': 'stage5-ground-%s.json', 'store': 'stage6-store-%s.json'}
PLACE_FLAGS = ('second_pass', 'upper_grouping', 'one_home', 'warrant', 'refresh_descriptions', 'co_grouping')


def check(plan):
    for key in ('run', 'records', 'order', 'base', 'questions', 'caps', 'stage_cash_cap_usd', 'cash_cap_usd',
                'absolute_ceiling_usd', 'prior_spent_usd', 'jev_reserve_usd'):
        if key not in plan:
            raise Stop('stage-7 plan: missing ' + key)
    given = set(plan.get('extracts_given') or {})
    fresh = {r['record_id'] for r in plan['records']}
    if set(plan['order']) != given | fresh or given & fresh:
        raise Stop('stage-7 plan: order must list every record once (fresh extract or given extract)')
    if plan['prior_spent_usd'] + plan['cash_cap_usd'] > plan['absolute_ceiling_usd'] + 1e-12:
        raise Stop('stage-7 plan: prior + total cap exceeds the absolute ceiling')
    return plan


def sub_plan(plan, p, stage, spent, paths):
    name = '%s-p%d-%s' % (plan['run'], p, stage)
    remaining = plan['cash_cap_usd'] - spent
    approval = '%s (stage 7, pass %d, %s; chained under the stage-7 approval)' % (plan.get('approval', ''), p, stage)
    sub = {'run': name, 'stage': stage, 'host': plan.get('host', 'knowledge-local'), 'caps': copy.deepcopy(plan['caps']),
           'cash_cap_usd': round(min(plan['stage_cash_cap_usd'], remaining), 9), 'absolute_ceiling_usd': plan['absolute_ceiling_usd'],
           'prior_spent_usd': round(plan['prior_spent_usd'] + spent, 9), 'jev_reserve_usd': plan['jev_reserve_usd'],
           'approval': approval if plan.get('approval') else '', 'note': 'stage 7 sub-run'}
    recs = {r['record_id']: r for r in plan['records']}
    if stage == 'extract':
        sub['records'] = [recs[rid] for rid in plan['order'] if rid in recs]
        return sub
    sub['records'] = [recs.get(rid, {'record_id': rid, 'path': 'given', 'sha256': ''}) for rid in plan['order']]
    sub['extracts'] = {rid: paths['extract'][rid] for rid in plan['order']}
    if stage == 'place':
        sub['base'] = plan['base']
        sub.update({k: plan['place_flags'][k] for k in PLACE_FLAGS if k in (plan.get('place_flags') or {})})
        return sub
    sub['places'] = {rid: paths['place'][rid] for rid in plan['order']}; sub['place_approval'] = approval
    if stage == 'write':
        return sub
    if stage == 'ground':
        sub['writes'] = {rid: paths['write'][rid] for rid in plan['order']}; sub['write_approval'] = approval
        return sub
    if stage == 'store':
        sub['grounds'] = {rid: paths['ground'][rid] for rid in plan['order']}; sub['ground_approval'] = approval
        return sub
    sub['questions'] = plan['questions']; sub['restore_dump'] = paths['store_dump']
    return sub


def run(plan, *, dry=False, run_stage=None, state_home=None):
    """run_stage(sub_plan, dry) -> stage_run result; production uses stage_run.run with production ports."""
    import stage_run
    check(plan)
    home = Path(state_home or STATE_HOME)
    run_stage = run_stage or (lambda sub, d: stage_run.run(sub, dry=d, ports_factory=stage_run.production_ports(sub)))
    out = home / 'runs' / plan['run']; out.mkdir(parents=True, exist_ok=True)
    spent, passes, outcome = 0.0, [], 'completed'
    for p in range(1, int(plan.get('passes', 2)) + 1):
        paths = {'extract': dict(plan.get('extracts_given') or {})}
        record = {'pass': p, 'subruns': []}
        for stage in STAGES:
            sub = sub_plan(plan, p, stage, spent, paths)
            save(home / 'plans' / (sub['run'] + '.json'), sub)
            done = home / 'runs' / sub['run'] / 'stage7-subrun.json'
            if done.exists() and load(done).get('outcome') == 'completed':
                result = load(done)
            else:
                if (home / 'runs' / sub['run'] / 'accounting-live.json').exists():
                    sub['resume'] = True; save(home / 'plans' / (sub['run'] + '.json'), sub)
                result = run_stage(sub, dry)
                if not dry:
                    save(done, result)
            acc = result.get('accounting') or {}
            spent += float(acc.get('cash_usd', 0.0)) + float(acc.get('pending_reserve_usd', 0.0))
            record['subruns'].append({'stage': stage, 'run': sub['run'], 'outcome': result.get('outcome'), 'cash_usd': acc.get('cash_usd')})
            if result.get('outcome') != 'completed':
                outcome = '%s: %s' % (sub['run'], result.get('outcome'))
                break
            sub_out = home / 'runs' / sub['run']
            if stage == 'extract':
                # stage 7 has no per-stage review: the fresh extracts are approved under the stage-7 approval for the chain
                import stagewise as sw
                fresh = {r['record_id'] for r in plan['records']}
                for rid in plan['order']:
                    if rid not in fresh:
                        continue
                    raw = sub_out / (REPORT['extract'] % rid); approved = sub_out / ('stage1-approved-%s.json' % rid)
                    if raw.exists() and not approved.exists():
                        save(approved, sw.approve(load(raw), sub['approval'] or 'stage-7 dry'))
                    paths['extract'][rid] = str(approved)
            elif stage in REPORT:
                paths[stage] = {rid: str(sub_out / (REPORT[stage] % rid)) for rid in plan['order']}
            if stage == 'store':
                paths['store_dump'] = str(sub_out / 'store-db.dump')
        passes.append(record)
        if outcome != 'completed' or dry:
            break
    summary = {'run': plan['run'], 'outcome': outcome, 'dry_run': dry, 'spent_usd': round(spent, 9), 'passes': passes}
    save(out / ('stage7-summary-dryrun.json' if dry else 'stage7-summary.json'), summary)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--plan', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    result = run(load(Path(args.plan)), dry=args.dry_run)
    print(json.dumps(result, ensure_ascii=False))
    ok = result['outcome'] == 'completed' or (args.dry_run and 'DRYRUN' in result['outcome'])
    raise SystemExit(0 if ok else 2)


if __name__ == '__main__':
    main()
