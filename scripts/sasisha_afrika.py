#!/usr/bin/env python3
"""
Inavuta viashiria vya uchumi vya nchi 54 za Afrika kutoka World Bank na IMF
na kuandika faili za JSON kwenye folda kuu ya mradi.

Inatumia maktaba za kawaida za Python tu, kwa hiyo hakuna usakinishaji.
"""

import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

MWAKA_WA_KUANZIA = 2000
MWAKA_WA_SASA = datetime.now(timezone.utc).year

# Nchi 54 za Afrika (ISO3)
NCHI_AFRIKA = [
    "DZA", "AGO", "BEN", "BWA", "BFA", "BDI", "CPV", "CMR", "CAF", "TCD",
    "COM", "COG", "COD", "CIV", "DJI", "EGY", "GNQ", "ERI", "SWZ", "ETH",
    "GAB", "GMB", "GHA", "GIN", "GNB", "KEN", "LSO", "LBR", "LBY", "MDG",
    "MWI", "MLI", "MRT", "MUS", "MAR", "MOZ", "NAM", "NER", "NGA", "RWA",
    "STP", "SEN", "SYC", "SLE", "SOM", "ZAF", "SSD", "SDN", "TZA", "TGO",
    "TUN", "UGA", "ZMB", "ZWE",
]
NCHI_SET = set(NCHI_AFRIKA)

# jina la faili: (msimbo wa World Bank, msimbo wa IMF, kipimo cha IMF)
# IMF inatoa Pato la Taifa kwa mabilioni ya dola, kwa hiyo tunazidisha kwa bilioni 1
VIASHIRIA = {
    "ukuaji":       ("NY.GDP.MKTP.KD.ZG", "NGDP_RPCH", 1),
    "mfumuko":      ("FP.CPI.TOTL.ZG", "PCPIPCH", 1),
    "pato":         ("NY.GDP.MKTP.CD", "NGDPD", 1_000_000_000),
    "pato_kwa_mtu": ("NY.GDP.PCAP.CD", "NGDPDPC", 1),
    "fdi":          ("BX.KLT.DINV.CD.WD", None, 1),
}


def pakua_json(url):
    ombi = urllib.request.Request(url, headers={"User-Agent": "TrenchyDataBot/1.0"})
    with urllib.request.urlopen(ombi, timeout=60) as jibu:
        return json.loads(jibu.read().decode("utf-8"))


def pata_world_bank(msimbo):
    """Inarudisha {ISO: {"jina": ..., "data": {mwaka: thamani}}}"""
    matokeo = {}
    ukurasa, jumla_kurasa = 1, 1
    while ukurasa <= jumla_kurasa:
        q = urllib.parse.urlencode({
            "format": "json",
            "per_page": "20000",
            "page": str(ukurasa),
            "date": f"{MWAKA_WA_KUANZIA}:{MWAKA_WA_SASA}",
        })
        jibu = pakua_json(f"https://api.worldbank.org/v2/country/all/indicator/{msimbo}?{q}")
        if not isinstance(jibu, list) or len(jibu) < 2 or not jibu[1]:
            raise RuntimeError(f"World Bank haikurudisha data kwa {msimbo}")

        meta, safu = jibu[0], jibu[1]
        jumla_kurasa = int(meta.get("pages", 1))
        for s in safu:
            iso = s.get("countryiso3code")
            thamani = s.get("value")
            if iso not in NCHI_SET or thamani is None:
                continue
            ingizo = matokeo.setdefault(iso, {"jina": s["country"]["value"], "data": {}})
            ingizo["data"][s["date"]] = thamani
        ukurasa += 1
    return matokeo


def pata_imf(msimbo, kipimo):
    """Inarudisha {ISO: {mwaka: thamani}} kwa nchi za Afrika tu"""
    jibu = pakua_json(f"https://www.imf.org/external/datamapper/api/v1/{msimbo}")
    thamani_zote = jibu["values"][msimbo]

    matokeo = {}
    for iso in NCHI_AFRIKA:
        mwaka_thamani = thamani_zote.get(iso) or {}
        safi = {}
        for mwaka, v in mwaka_thamani.items():
            if v is None or not (MWAKA_WA_KUANZIA <= int(mwaka) <= MWAKA_WA_SASA):
                continue
            safi[mwaka] = round(v * kipimo, 4)
        if safi:
            matokeo[iso] = safi
    return matokeo


def andaa_kiashiria(jina, wb_msimbo, imf_msimbo, kipimo):
    # Ikiwa World Bank imeshindwa, kosa linasimama hapa na faili la zamani linabaki
    wb = pata_world_bank(wb_msimbo)

    # Ikiwa IMF imeshindwa, tunaendelea na World Bank pekee
    try:
        imf = pata_imf(imf_msimbo, kipimo) if imf_msimbo else {}
    except Exception as kosa:
        print(f"ONYO: IMF haikupatikana kwa {jina}: {kosa}", file=sys.stderr)
        imf = {}

    nchi = {}
    for iso in NCHI_AFRIKA:
        wb_nchi = wb.get(iso)
        imf_nchi = imf.get(iso)
        if not wb_nchi and not imf_nchi:
            continue
        nchi[iso] = {
            "jina": wb_nchi["jina"] if wb_nchi else iso,
            "world_bank": wb_nchi["data"] if wb_nchi else {},
            "imf": imf_nchi or {},
        }
    return nchi


def main():
    sasa = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    walioshindwa = 0

    for jina, (wb_msimbo, imf_msimbo, kipimo) in VIASHIRIA.items():
        faili = f"afrika_{jina}.json"
        try:
            nchi = andaa_kiashiria(jina, wb_msimbo, imf_msimbo, kipimo)
            if not nchi:
                raise RuntimeError("hakuna data")

            matokeo = {
                "imesasishwa": sasa,
                "vyanzo": {
                    "World Bank": "https://data.worldbank.org",
                    "IMF": "https://www.imf.org/external/datamapper",
                },
                "kiashiria": {"world_bank": wb_msimbo, "imf": imf_msimbo},
                "nchi": nchi,
            }
            with open(faili, "w", encoding="utf-8") as f:
                json.dump(matokeo, f, ensure_ascii=False, indent=2)
            print(f"OK: {faili} ({len(nchi)} nchi)")
        except Exception as kosa:
            walioshindwa += 1
            print(f"HITILAFU: {faili} haikusasishwa: {kosa}", file=sys.stderr)

    # Ikiwa viashiria vyote vimeshindwa, workflow nzima ionyeshe kosa
    if walioshindwa == len(VIASHIRIA):
        sys.exit(1)


if __name__ == "__main__":
    main()
