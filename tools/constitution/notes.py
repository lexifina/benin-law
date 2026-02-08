"""Write constitution/notes.json (status and source notes) and its line in constitution/README.md.

    python -X utf8 tools/constitution/notes.py [--repo .]

- notes: the version of 7 November 2019 (117 provisions changed, Art. 138 inserted) is the text of the Loi n° 2019-40
  du 07 novembre 2019 portant révision de la loi n° 90-32 du 11 décembre 1990 portant Constitution de la République du
  Bénin, as listed by the Secrétariat Général du Gouvernement (https://sgg.gouv.bj/doc/loi-2019-40/); its commit on
  main credits no law.
- status: Art. 157-3 (transitional: end of the mandate of the President in office at the oath of the President
  elected in 2021) is spent; the oath falls on the fourth Sunday of May of the electoral year (Art. 153-3), 23 May 2021.
  Art. 157-2 (mandate of the deputies elected in 2023 ends when those elected in 2026 take office) is spent: the
  Assemblée nationale reports the tenth legislature installed on 8 February 2026. Art. 157-1 (communal councillors)
  is not marked: no official record of the installation of the councils elected in 2026 was found.
"""
import json
import os
import sys

NOTES = {
    "status": [
        {"provision": "Art. 157-3", "state": "spent",
         "by": "prestation de serment du Président de la République élu en 2021 (art. 157-3; art. 153-3: quatrième "
               "dimanche du mois de mai de l'année électorale)",
         "date": "2021-05-23", "source": "https://sgg.gouv.bj/doc/loi-2019-40/"},
        {"provision": "Art. 157-2", "state": "spent",
         "by": "entrée en fonction des députés élus en 2026 (dixième législature, installée le 8 février 2026), "
               "terme du mandat des députés élus en 2023 (art. 157-2)",
         "date": "2026-02-08",
         "source": "https://assemblee-nationale.bj/index.php/2026/02/08/"
                   "assemblee-nationale-la-dixieme-legislature-officiellement-installee/",
         "basis": "own terms; event/date confirmed by Assemblée nationale (assemblee-nationale.bj)"},
    ],
    "notes": [
        {"provision": "version du 2019-11-07 (117 dispositions modifiées, art. 138 inséré)",
         "note": "Loi N° 2019-40 du 07 novembre 2019 portant révision de la loi numéro 90-32 du 11 décembre 1990 "
                 "portant Constitution de la République du Bénin",
         "source": "https://sgg.gouv.bj/doc/loi-2019-40/"},
    ],
}
LINE = ("Notes de statut et de source (dispositions transitoires épuisées, loi n° 2019-40 pour la version du "
        "7 novembre 2019) : [notes.json](notes.json).")


def main():
    repo = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else "."
    folder = os.path.join(repo, "constitution")
    with open(os.path.join(folder, "notes.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(NOTES, f, ensure_ascii=False, indent=2)
        f.write("\n")
    path = os.path.join(folder, "README.md")
    lines = open(path, encoding="utf-8").read().split("\n")
    if LINE not in lines:
        lines[4:4] = [LINE, ""]
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))


if __name__ == "__main__":
    main()
