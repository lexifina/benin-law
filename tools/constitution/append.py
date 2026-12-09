"""Appends the 2025 revision of Benin's Constitution to the benin-law repository (append-only: one new commit on top of main).

    python -X utf8 tools/constitution/append.py --repo DIR [--offline] [--dry-run]

constitution/ holds the Constitution of 11 December 1990 (loi n° 90-32), one file per provision (art-NNN.md,
art-NNN-NN.md for an inserted article, art-062-01-01.md for 62-1-1, preambule.md, titre-NN.md), with the 1990 text
and the 2019 revision (loi n° 2019-40) already on main. This script adds the next version:

    Loi n° 2025-20 du 17 décembre 2025 modifiant et complétant la loi n° 90-32 du 11 décembre 1990 portant
    Constitution de la République du Bénin, telle que révisée par la loi n° 2019-40 du 07 novembre 2019.

Adopted by the Assemblée nationale on 14 November 2025, found conforming by the Cour constitutionnelle (DCC 25-293 of
12 December 2025), promulgated on 17 December 2025 and in force from promulgation (its article 2).

1. Downloads the official PDF from the Secrétariat général du Gouvernement (SOURCE) and checks its sha256 (skipped
   with --offline). The PDF is a scan without a text layer, so its text is transcribed in loi-2025-20.md next to this
   script: one "### <article>" block per article the law writes out, one line per paragraph.
2. Article 1 of the law writes out in full the new text of articles 22, 42, 44, 53, 57, 58, 68, 79, 80, 86, 105, 114,
   117, 123, 135, 137 and 151, and of the created articles 4-1, 5-1, 62-1-1, 79-1, 113-1 to 113-6, 121-1, 121-2, 122
   (which replaces the old 122, whose text moves to 121-1) and 157-4, and creates the heading "III - DU SENAT" in
   Titre IV. Each block replaces or creates its file. The heading goes at the end of art-113.md, where this repository
   keeps a heading that falls between two articles (as art-093.md and art-134-06.md do). Article 136 is named in the
   law's list of modified articles, but the law gives no new text for it and the consolidated text keeps it as it was,
   so art-136.md is unchanged.
3. The text is set in the repository's style: straight quotes, no space before ; : ? !, and the law's closing quote
   mark after article 157-4 (which ends the quoted block opened before article 4-1) dropped.
4. Rewrites constitution/README.md in its own format (one more version, a row per new provision, counts and
   last-changed dates) and adds a note on the 2025 version with its source, retrieval date and sha256.
5. Commits with author "Loi n° 2025-20 <loi-2025-20@lexifina.invalid>", dated noon Africa/Porto-Novo (UTC+1) on the
   in-force day, and committer Lexifina <benin-law@lexifina.com> dated now (never earlier than main's head).

The result was checked against the consolidated text "Texte de la Constitution révisée du 17 décembre 2025" published
by the Cour constitutionnelle (CONSOLIDATED; also a scan, marked "document à usage administratif"). It marks the same
articles as created or modified and has the same text, except in three places (DIFFERENCES), where this repository
follows the promulgated law.
Run it on a checkout of main from before this commit; it refuses to run twice.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import textwrap
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSCRIPTION = HERE / 'loi-2025-20.md'
PAGE = 'https://sgg.gouv.bj/doc/loi-2025-20/'
SOURCE = 'https://sgg.gouv.bj/doc/loi-2025-20/download'
SOURCE_SHA256 = '05e0da4d7ca1196dc7bfde07b1e2ca21dd40f49765b4949145bec089b0005b40'
CONSOLIDATED = 'https://courconstitutionnelle.bj/files/documents/1776281473_texte_de_la_cons.pdf'
CONSOLIDATED_SHA256 = 'e7345e007658f4a8f55decc265252134bf24675e56e2f1ddedef8f6f48fc8a75'
RETRIEVED = '2026-12-09'
IN_FORCE = '2025-12-17'
AUTHOR = ('Loi n° 2025-20', 'loi-2025-20@lexifina.invalid')
AUTHOR_DATE = f'{IN_FORCE}T12:00:00+01:00'
COMMITTER = ('Lexifina', 'benin-law@lexifina.com')
TITLE = ('Loi n° 2025-20 du 17 décembre 2025 modifiant et complétant la loi n° 90-32 du 11 décembre 1990 portant '
         'Constitution de la République du Bénin, telle que révisée par la loi n° 2019-40 du 07 novembre 2019')
# Blocks of the transcription that create a provision; every other block replaces one.
CREATED = {'4-1', '5-1', '62-1-1', '79-1', '113-1', '113-2', '113-3', '113-4', '113-5', '113-6', '121-1', '121-2',
           '157-4'}
HEADING_AFTER = 'art-113'  # "III - DU SENAT" precedes article 113-1
DIFFERENCES = ('Art. 4-1 ("l\'Etat de droit" for "l\'Etat"), Art. 5-1 ("avant la deuxième année électorale" for '
               '"avant l\'année électorale", and "jusqu\'à douze mois de la fin de son mandat" for "jusqu\'à douze mois '
               'avant l\'année électorale suivante") and Art. 137 ("de la chambre de l\'instruction ayant juridiction", '
               'without "de la cour d\'appel")')


def key(num: str) -> str:
    """'62-1-1' -> 'art-062-01-01' (the repository's file names)."""
    first, *rest = num.split('-')
    return '-'.join([f'art-{int(first):03d}'] + [f'{int(x):02d}' for x in rest])


def sort_key(k: str):
    if k.startswith('art-'):
        return (0, [int(x) for x in k[4:].split('-')])
    if k == 'preambule':
        return (1, [])
    return (2, [int(x) for x in k[6:].split('-')])


def style(line: str) -> str:
    line = line.replace('’', "'").replace('« ', '"').replace(' »', '"')
    line = line.replace('«', '"').replace('»', '"')
    return re.sub(r'[  ]+([;:?!])', r'\1', line).rstrip()


def blocks() -> dict[str, list[str]]:
    """The '### <article>' blocks of the transcription, up to the law's article 2."""
    text = TRANSCRIPTION.read_text(encoding='utf-8').split('\n---\n', 1)[1]
    text = text.split('\n## Article 2', 1)[0]
    out: dict[str, list[str]] = {}
    for part in re.split(r'^### ', text, flags=re.M)[1:]:
        head, *lines = part.split('\n')
        out[head.strip()] = [ln for ln in lines if ln.strip()]
    last = out['157-4']
    if not last[-1].endswith(' ».'):
        sys.exit('157-4 should end with the closing quote of the law\'s quoted block')
    last[-1] = last[-1][:-3] + '.'
    return out


def git(repo: Path, *args: str, env: dict | None = None, inp: str | None = None) -> str:
    r = subprocess.run(['git', '-C', str(repo), '-c', 'core.autocrlf=false', *args], capture_output=True, text=True,
                       encoding='utf-8', env=env, input=inp)
    if r.returncode:
        sys.exit(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def readme(old: str, touched: dict[str, str], note: str) -> str:
    lines = old.rstrip('\n').split('\n')
    m = re.match(r'(.*) · (\d+) versions, from (\S+) \(latest in force: [^)]+\)(.*)$', lines[2])
    if not m:
        sys.exit('constitution/README.md: unexpected header line')
    header = f'{m.group(1)} · {int(m.group(2)) + 1} versions, from {m.group(3)} (latest in force: {IN_FORCE}){m.group(4)}'
    rows: dict[str, list[str]] = {}
    for ln in lines[6:]:
        if not ln.startswith('| '):
            break
        label, link, count, last = [c.strip() for c in ln.strip('|').split('|')]
        k = re.search(r'\]\(([^)]+)\.md\)', link).group(1)
        rows[k] = [label, count, last]
    for k, label in touched.items():
        if k in rows:
            rows[k][1] = str(int(rows[k][1]) + 1)
            rows[k][2] = IN_FORCE
        else:
            rows[k] = [label, '1', IN_FORCE]
    body = [f'| {rows[k][0]} | [{k}.md]({k}.md) | {rows[k][1]} | {rows[k][2]} |' for k in sorted(rows, key=sort_key)]
    return '\n'.join(lines[:2] + [header] + lines[3:6] + body) + '\n\n' + note


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--offline', action='store_true', help='do not download the source PDF to check its sha256')
    ap.add_argument('--dry-run', action='store_true', help='write the files but do not commit')
    a = ap.parse_args()
    repo = a.repo.resolve()
    const = repo / 'constitution'
    if (const / 'art-113-01.md').exists():
        sys.exit('the 2025 version is already in this checkout')
    if not a.offline:
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=300) as r:
            got = hashlib.sha256(r.read()).hexdigest()
        if got != SOURCE_SHA256:
            sys.exit(f'source PDF changed: sha256 {got}')

    bl = blocks()
    heading = bl.pop('heading III')
    touched: dict[str, str] = {}
    inserted, changed = [], []
    for num, lines in bl.items():
        k = key(num)
        path = const / f'{k}.md'
        if (num in CREATED) == path.exists():
            sys.exit(f'Art. {num}: expected it to {"not " if num in CREATED else ""}exist before the law')
        path.write_text('\n'.join([f'# Art. {num}'] + [style(x) for x in lines]) + '\n', encoding='utf-8',
                        newline='\n')
        touched[k] = f'Art. {num}'
        (inserted if num in CREATED else changed).append(num)
    h = const / f'{HEADING_AFTER}.md'
    h.write_text(h.read_text(encoding='utf-8').rstrip('\n') + '\n' + '\n'.join(style(x) for x in heading) + '\n',
                 encoding='utf-8', newline='\n')
    touched[HEADING_AFTER] = 'Art. 113'

    order = lambda xs: sorted(xs, key=lambda n: [int(x) for x in n.split('-')])  # noqa: E731
    inserted, changed = order(inserted), order(changed)
    sha_t = hashlib.sha256(TRANSCRIPTION.read_bytes()).hexdigest()
    note = '\n'.join([
        f'## Version of {IN_FORCE}', '',
        f'{TITLE}.', '',
        'Adopted by the Assemblée nationale on 14 November 2025; found conforming to the Constitution by the Cour '
        'constitutionnelle (DCC 25-293, 12 December 2025); promulgated on 17 December 2025 and in force from '
        'promulgation (article 2 of the law).', '',
        f'- Source: official text of the Secrétariat général du Gouvernement, <{PAGE}> (PDF <{SOURCE}>, sha256 '
        f'`{SOURCE_SHA256}`), retrieved {RETRIEVED}. The PDF is a scan; its text is transcribed in '
        f'[tools/constitution/loi-2025-20.md](../tools/constitution/loi-2025-20.md) (sha256 `{sha_t}`).',
        f'- Checked against the consolidated text published by the Cour constitutionnelle, "Texte de la Constitution '
        f'révisée du 17 décembre 2025" (<{CONSOLIDATED}>, sha256 `{CONSOLIDATED_SHA256}`, retrieved {RETRIEVED}), '
        f'marked "document à usage administratif". It marks the same articles as created or modified and has the '
        f'same text, except in {DIFFERENCES}. The text here is the promulgated law\'s.',
        '- Inserted: ' + ', '.join(f'Art. {n}' for n in inserted) + '; the heading "III - DU SENAT" of Titre IV, at '
        'the end of [art-113.md](art-113.md).',
        '- Replaced: ' + ', '.join(f'Art. {n}' for n in changed) + '. The law lists Art. 136 among the modified '
        'articles but gives no new text for it; it is unchanged, as in the consolidated text.', ''])
    (const / 'README.md').write_text(readme((const / 'README.md').read_text(encoding='utf-8'), touched, note),
                                     encoding='utf-8', newline='\n')
    if a.dry_run:
        print(f'wrote {len(touched)} provisions; not committed')
        return

    def wrap(s: str) -> str:
        return '\n'.join(textwrap.wrap(s, 100, break_long_words=False, break_on_hyphens=False))

    labels = [f'Art. {n}' for n in order(inserted + changed + ['113'])]
    msg = '\n\n'.join([
        f'Constitution: {len(touched)} provisions (Loi n° 2025-20)',
        wrap(TITLE),
        wrap('Constitution, inserted: ' + ', '.join(f'Art. {n}' for n in inserted) + '; heading III - DU SENAT '
             '(Titre IV), at the end of Art. 113') + '\n' + wrap('Constitution, changed: '
                                                                 + ', '.join(f'Art. {n}' for n in changed)),
        wrap('Official text of the Secrétariat général du Gouvernement, a scan, transcribed. Adopted by the '
             'Assemblée nationale on 14 November 2025, found conforming by the Cour constitutionnelle (DCC 25-293 '
             'of 12 December 2025), in force from its promulgation (article 2). Art. 136 is named among the modified '
             'articles but the law gives it no new text; it is unchanged, as in the consolidated text of the Cour '
             'constitutionnelle.'),
        wrap('That consolidated text ("document à usage administratif") has the same text as the law except in '
             f'{DIFFERENCES}; the text here is the promulgated law\'s.'),
        '\n'.join(['Law: Loi n° 2025-20', 'Kind: constitution', f'Enacted: {IN_FORCE}', f'In-force: {IN_FORCE}',
                   f'Source: {SOURCE}', f'Source-sha256: {SOURCE_SHA256}', 'Words-changed: yes',
                   'Affecting: Constitution ' + ', '.join(labels), f'Consolidated: {CONSOLIDATED}'])]) + '\n'
    head_ct = int(git(repo, 'log', '-1', '--format=%ct', 'HEAD').strip())
    now = max(int(time.time()), head_ct + 1)
    env = dict(os.environ, GIT_AUTHOR_NAME=AUTHOR[0], GIT_AUTHOR_EMAIL=AUTHOR[1], GIT_AUTHOR_DATE=AUTHOR_DATE,
               GIT_COMMITTER_NAME=COMMITTER[0], GIT_COMMITTER_EMAIL=COMMITTER[1], GIT_COMMITTER_DATE=f'{now} +0000')
    git(repo, 'add', '--', 'constitution')
    git(repo, '-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}', 'commit', '-q', '-F', '-',
        env=env, inp=msg)
    print(git(repo, 'log', '-1', '--format=%H %an <%ae> %ad | %cn <%ce> %cd', '--date=iso').strip())


if __name__ == '__main__':
    main()
