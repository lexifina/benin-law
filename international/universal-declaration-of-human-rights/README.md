# Déclaration universelle des droits de l'homme

Reference text: an international instrument named by the Constitution (préambule et article 40: la Déclaration universelle des droits de l'homme de 1948). It is not this state's own
legislation; it is held here because the Constitution relies on it.

- Instrument: United Nations General Assembly resolution 217 A (III), adopted at Paris on 10 December 1948.
- Text: the French text published by the United Nations (un.org),
  <https://www.un.org/fr/about-us/universal-declaration-of-human-rights>, retrieved 2026-12-10; sha256 of the page `321148c789404e784969cb99aed41a9a4b8c1a17b9637f7c9f87838d4059f9af`.
- Files: `preamble.md`, `art-001.md` to `art-030.md` (one per article, one paragraph per
  line of the source), `closing.md` where the text has a closing clause, and `structure.md` (the part and chapter
  headings, each with the article it precedes). Every line written was checked against the page (58/58).
- Reproduce: `python -X utf8 tools/constitution/intl_texts.py udhr fr --repo .`
