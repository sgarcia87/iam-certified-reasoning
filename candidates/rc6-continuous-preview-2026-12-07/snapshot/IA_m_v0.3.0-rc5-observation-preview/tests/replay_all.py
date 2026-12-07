#!/usr/bin/env python3
"""Reproduce checks in isolated copies, keeping frozen ZIP contents untouched.
Full mode includes historical Python suites and original selector. Optional Lean,
FLINT and PARI/GP generation are not part of this script.
"""
from pathlib import Path
import argparse,concurrent.futures,os,json,shutil,subprocess,sys,tempfile,hashlib,time
ROOT=Path(__file__).resolve().parents[1]
PY=sys.executable
ENV={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
WRAP="""import sys,runpy;sys.path.insert(0,sys.argv[1]);import iam_observation as new;import iam_rc4,iam_rc5_preview;iam_rc4.Gateway=iam_rc5_preview.Gateway=new.Gateway;path=sys.argv[2];sys.argv=sys.argv[2:];sys.path.insert(0,str(__import__('pathlib').Path(path).parent));runpy.run_path(path,run_name='__main__')"""
def manifest(root):
    for line in (root/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1);assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--quick',action='store_true');p.add_argument('--jobs',type=int,default=3);p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert 1<=a.jobs<=5;assert __debug__;out=a.output.resolve();assert ROOT not in out.parents and out!=ROOT,'output must be outside frozen package';out.mkdir(parents=True,exist_ok=False)
    manifest(ROOT)
    with tempfile.TemporaryDirectory(prefix='iam_observe_replay_') as td:
        w=Path(td);N=w/'candidate';shutil.copytree(ROOT,N,ignore=shutil.ignore_patterns('replay_logs','__pycache__'));P=N/'IA_m_v0.3.0-rc5-m09-preview';R=P/'IA_m_v0.3.0-rc4-experimental';F=R/'IA_m_v0.3.0-rc3';L=w/'legacy';shutil.copytree(F,L);S=w/'selector';shutil.copytree(N/'sources/Homometria_selector_sondas',S);C=L/'core';K=w/'legacy_core';shutil.copytree(C,K);PRE=w/'protected';shutil.copytree(P,PRE);PR=PRE/'IA_m_v0.3.0-rc4-experimental';T=PR/'tests_rc4'
        jobs=[]
        def add(name,cwd,args,timeout=240,ext='log'):jobs.append((name,cwd,[PY,'-B',*args.split()] if isinstance(args,str) else args,timeout,ext))
        add('joint',N,'tests/test_joint.py');add('policy',N,'tests/test_policy.py');add('legacy_gateway',N,'tests/test_legacy_gateway.py',360)
        add('selector_test',S,'test_selector.py');add('selector_cli',S,'reproducir_cli.py');add('selector_catalog',S,'catalog_scan.py');add('legacy_core',K,'test_integration.py',360)
        def protected(name,script,args=(),ext='jsonl'):
            add(name,script.parent,[PY,'-B','-c',WRAP,str(N),str(script),*args],300,ext)
        protected('m09_special',PRE/'tests/test_m09.py',ext='log');protected('m09_scale',PRE/'tests/test_scale.py',ext='log')
        if not a.quick:
            for b in ('python','numpy'):
                for m in ('isolated','persistent'):protected(f'history_{b}_{m}',T/'test_rc4.py',('history',b,m))
            for b in ('banco_entrada','casos_nuevos','regresion','banco_fresco','banco_dimensiones_4_6_8'):protected('bank_'+b,T/'test_rc4.py',('bank',b+'.jsonl'))
            protected('mixed',T/'test_rc4.py',('mixed',));protected('attacks',T/'test_rc4.py',('attacks',))
            for name,args in [('legacy_0_10','tests/test_legacy.py 0 10'),('legacy_10_19','tests/test_legacy.py 10 19'),('legacy_new','tests/test_legacy.py new'),('candidate_invalid','tests/test_candidate.py invalid'),('candidate_finite','tests/test_candidate.py 0 3'),('candidate_theta','tests/test_candidate.py 5 12'),('candidate_real_optimum','tests/test_candidate.py 3 4'),('candidate_real_inadequate','tests/test_candidate.py 4 5'),('candidate_real_history','tests/test_candidate.py history'),('rc3_controls0','tests/test_rc3.py controls 0'),('rc3_controls1','tests/test_rc3.py controls 1'),('rc3_controls2','tests/test_rc3.py controls 2'),('rc3_historical0','tests/test_rc3.py historical 0 7'),('rc3_historical1','tests/test_rc3.py historical 7 9'),('rc3_historical2','tests/test_rc3.py historical 9 10'),('rc3_small','tests/test_rc3.py small 0 64'),('rc3_finite0','tests/test_rc3.py finite 0 12'),('rc3_finite1','tests/test_rc3.py finite 12 24'),('rc2_proofs','tests/test_proofs.py')]:add(name,L,args,360)
            for name,cmd in [('scalable','tests/scalable_observation/test_scalable.py'),('scalable_gateway','tests/scalable_observation/test_gateway.py'),('robust','tests/robust_observation/test_robust.py'),('robust_survivors','tests/robust_observation/audit_survivors.py'),('robust_gateway_new','tests/robust_observation/test_gateway.py new'),('robust_gateway_frozen','tests/robust_observation/test_gateway.py frozen'),('robust_gateway_legacy','tests/robust_observation/test_gateway.py legacy'),('sympy_gateway','tests/sympy_comparison/test_gateway.py'),('adaptive_minimax','tests/adaptive_repeats/test_adaptive.py minimax'),('adaptive_replay','tests/adaptive_repeats/test_adaptive.py replay'),('adaptive_affine','tests/adaptive_repeats/test_adaptive.py affine'),('adaptive_gateway_new','tests/adaptive_repeats/test_gateway.py new'),('adaptive_gateway_legacy','tests/adaptive_repeats/test_gateway.py legacy'),('recursive_offline','tests/recursive_hints/verify_bank_offline.py'),('recursive_negative','tests/recursive_hints/test_recursive.py negative')]:add(name,C,cmd,300)
            add('sympy_benchmark',C,[PY,'-B','tests/sympy_comparison/benchmark.py','--output',str(out/'sympy_benchmark.json')],360)
            for i in range(0,24,6):add(f'recursive_online_{i}',C,f'tests/recursive_hints/test_recursive.py {i} {i+6}',300)
        def run(j):
            name,cwd,cmd,timeout,ext=j;t=time.monotonic()
            with (out/(name+'.'+ext)).open('wb') as f:
                try:code=subprocess.run(cmd,cwd=cwd,env=ENV,stdout=f,stderr=subprocess.STDOUT,timeout=timeout).returncode
                except subprocess.TimeoutExpired:code=124
            r={'suite':name,'exit':code,'seconds':round(time.monotonic()-t,3)};print(json.dumps(r),flush=True);return r
        # New tests can regenerate shared example records; run policy only after joint, and
        # do not run the frozen core test_integration writer in the historical replay copy.
        first=[x for x in jobs if x[0]=='joint'];results=[run(j) for j in first]
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:results+=list(ex.map(run,[j for j in jobs if j[0]!='joint']))
        if not a.quick:
            add('historical_check',T,[PY,'-B',str(T/'check_historical.py'),str(out)])
            protected('mixed_recheck',T/'recheck_mixed.py',(str(out/'mixed.jsonl'),))
            results+= [run(j) for j in jobs[-2:]]
            # RC4 bank scripts return abstention on resource limits; compare ALL outcomes.
            banks=[]
            for f in out.glob('bank_*.jsonl'):
                for line in f.read_text().splitlines():
                    row=json.loads(line)
                    if 'actual' in row:banks.append(row)
            assert len(banks)==335 and all(r['actual']==r['expected'] for r in banks),'RC4 regression outcomes differ'
            mixed=[json.loads(line) for line in (out/'mixed.jsonl').read_text().splitlines()];assert sum(r.get('verified',False) for r in mixed)==96
        (out/'summary.json').write_text(json.dumps(results,indent=2)+'\n')
        assert all(r['exit']==0 for r in results),'one or more tests failed or timed out; consult logs'
    manifest(ROOT)
if __name__=='__main__':main()
