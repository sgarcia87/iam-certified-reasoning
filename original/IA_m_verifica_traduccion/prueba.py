"""Source-role grammar extracted from Dot's original translation benchmark.
Only parser definitions are included; no model client or benchmark runner.
"""
import re

C_PAT=[
    r'Suppose (?P<a>\d+)\*x and (?P<b>\d+)\*y leave identical remainders modulo (?P<m>\d+)\. Test the inference: x and y coincide modulo (?P<t>\d+)\.',
    r'Modulo (?P<m>\d+), the residue of (?P<b>\d+)\*y equals the residue of (?P<a>\d+)\*x\. The proposed conclusion is that x and y are congruent modulo (?P<t>\d+)\.',
    r'A colleague compares (?P<a>\d+)\*x with (?P<b>\d+)\*y modulo (?P<m>\d+) and finds equal residues\. They claim x and y have equal residues modulo (?P<t>\d+)\.',
    r'En módulo (?P<m>\d+), (?P<a>\d+)\*x y (?P<b>\d+)\*y dan el mismo resto\. Se afirma que x e y son congruentes módulo (?P<t>\d+)\.',
    r'Los residuos de (?P<b>\d+)\*y y (?P<a>\d+)\*x coinciden módulo (?P<m>\d+)\. La conclusión propuesta es que x e y coinciden módulo (?P<t>\d+)\.',
    r'Se comparan (?P<a>\d+)\*x y (?P<b>\d+)\*y módulo (?P<m>\d+) y se obtienen restos iguales\. ¿Se deduce la congruencia de x e y módulo (?P<t>\d+)\?'
]
T_PAT=[
    r'Take prime (?P<p>\d+) and index (?P<n>\d+)\. Read the (?P<o>series|derivative) only modulo pi\^(?P<k>\d+)\. Claim: the unknown coefficient b is determined modulo p\.',
    r'At index (?P<n>\d+) for prime (?P<p>\d+), a measurement of the (?P<o>series|derivative) is reported modulo pi\^(?P<k>\d+)\. Does that identify the residue of b modulo p\?',
    r'A measurement modulo pi\^(?P<k>\d+) is taken from the (?P<o>series|derivative) for prime (?P<p>\d+), at index (?P<n>\d+)\. The residue of b modulo p is claimed to be identifiable\.',
    r'Para el primo (?P<p>\d+) y el índice (?P<n>\d+), solo se lee la (?P<o>serie|derivada) módulo pi\^(?P<k>\d+)\. Se afirma que el dato determina b módulo p\.',
    r'En el índice (?P<n>\d+) con primo (?P<p>\d+), la medición de la (?P<o>serie|derivada) se expresa módulo pi\^(?P<k>\d+)\. ¿Queda determinado b módulo p\?',
    r'Se toma una medición módulo pi\^(?P<k>\d+) de la (?P<o>serie|derivada), para primo (?P<p>\d+) e índice (?P<n>\d+)\. Se afirma que identifica el residuo de b módulo p\.',
    r'Take prime (?P<p>\d+) and index (?P<n>\d+)\. The (?P<o>series|derivative) measurement is modulo either pi\^(?P<k>\d+) or pi\^(?P<k2>\d+); the actual one is unspecified\. Claim: b is determined modulo p for the actual measurement\.'
]
def source(f,s):
    for pat in C_PAT if f=='C' else T_PAT:
        z=re.fullmatch(pat,s)
        if not z:continue
        d=z.groupdict()
        if f=='C':ans=[int(d[k]) for k in ('a','b','m','t')]; roles=('a','b','m','t')
        else:
            ans=[int(d[k]) for k in ('p','n','k')]+[int(d.get('k2',0)),int(d['o'] in ('derivative','derivada'))]
            roles=tuple(d)
        return ans,{k:{'text':z[k],'span':z.span(k)} for k in roles}
    return None,{}
