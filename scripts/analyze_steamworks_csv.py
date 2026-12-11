#!/usr/bin/env python3
"""
Steamworks 曝光量与愿望单全量 CSV 通用量化分析脚本。

支持功能：
1. 严格对账总计 / 发售前 / 发售后三份 navtrafficstats CSV（同时兼容中文与英文表头）；
2. 切分 5 大 CTR 数据池，剥离“访问 > 曝光”失真口径与零曝光入口，计算真实自然 CTR；
3. 按总曝光排序输出全渠道发售前 vs 发售后对比；
4. 按 8 大语言区汇总全球曝光，并自动检出异常高访曝比（疑似爬虫/代理池）国家清单；
5. 若提供地区/每日愿望单 CSV，自动汇总各国愿望单新增/退订/转化及发售前后日均节奏。
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

LANGUAGE_GROUPS: Dict[str, List[str]] = {
    "华语区 (HK+CN+TW+MO)": ["HK", "CN", "TW", "MO"],
    "英语核心区 (US+CA+GB+AU+NZ+IE)": ["US", "CA", "GB", "AU", "NZ", "IE"],
    "日韩区 (JP+KR)": ["JP", "KR"],
    "俄语/独联体 (RU+UA+KZ+BY+UZ+KG)": ["RU", "UA", "KZ", "BY", "UZ", "KG"],
    "德语区 (DE+AT+CH)": ["DE", "AT", "CH"],
    "葡语/拉美 (BR+PT+AR+MX+CO+CL+PE+VE+EC+UY+PY+BO)": [
        "BR", "PT", "AR", "MX", "CO", "CL", "PE", "VE", "EC", "UY", "PY", "BO",
    ],
    "法西意欧洲 (FR+BE+ES+IT)": ["FR", "BE", "ES", "IT"],
    "东南亚 (SG+TH+MY+ID+PH+VN)": ["SG", "TH", "MY", "ID", "PH", "VN"],
}

COUNTRY_CATEGORY_NAMES = {"国家/地区", "Country", "Country/Region", "Countries/Regions"}
NON_CLICKABLE_CATEGORIES = {
    "Steam 客户端 - 好友游戏中通知",
    "Steam Client - Friend Playing Notifications",
    "Steam Client - In-Game Friend Notifications",
}

# Common country-name to ISO-2 mapping for cross-linking regional wishlist CSV with traffic CSV
COUNTRY_NAME_TO_ISO2 = {
    "China": "CN",
    "Hong Kong": "HK",
    "Taiwan": "TW",
    "United States": "US",
    "Japan": "JP",
    "Korea Republic of": "KR",
    "Korea, Republic of": "KR",
    "Germany": "DE",
    "Russian Federation": "RU",
    "France": "FR",
    "United Kingdom": "GB",
    "Brazil": "BR",
    "Canada": "CA",
    "Australia": "AU",
    "Kazakhstan": "KZ",
    "Spain": "ES",
    "Netherlands": "NL",
    "Austria": "AT",
    "Poland": "PL",
    "Italy": "IT",
    "Turkey": "TR",
    "Ukraine": "UA",
    "Singapore": "SG",
    "Thailand": "TH",
    "Malaysia": "MY",
    "Mexico": "MX",
    "Argentina": "AR",
}


def safe_int(val: str) -> int:
    s = (val or "").strip().replace(",", "")
    if not s:
        return 0
    return int(float(s))


def pct(num: int, den: int) -> str:
    return f"{num / den * 100:.2f}%" if den > 0 else "-"


def load_traffic_csv(
    path: str,
) -> Tuple[Dict[str, List[int]], Dict[Tuple[str, str], Tuple[int, int]], Dict[str, Tuple[int, int]]]:
    pages: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
    features: Dict[Tuple[str, str], Tuple[int, int]] = {}
    countries: Dict[str, Tuple[int, int]] = {}

    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)  # skip header
        for row in reader:
            if len(row) < 4:
                continue
            cat = row[0].strip()
            feat = row[1].strip()
            imp = safe_int(row[2])
            vis = safe_int(row[3])
            if cat in COUNTRY_CATEGORY_NAMES:
                countries[feat] = (imp, vis)
            else:
                pages[cat][0] += imp
                pages[cat][1] += vis
                prev_i, prev_v = features.get((cat, feat), (0, 0))
                features[(cat, feat)] = (prev_i + imp, prev_v + vis)

    return pages, features, countries


def load_regional_wishlists(path: str) -> Dict[str, List[int]]:
    wl: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0, 0])  # adds, deletes, purchases, gifts
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 8:
                continue
            date_str = row[0].strip()
            if len(date_str) == 10 and date_str[4] == "-" and date_str[7] == "-":
                country = row[2].strip()
                wl[country][0] += safe_int(row[4])
                wl[country][1] += safe_int(row[5])
                wl[country][2] += safe_int(row[6])
                wl[country][3] += safe_int(row[7])
    return wl


def load_daily_wishlists(path: str) -> List[Tuple[str, int, int, int, int]]:
    rows: List[Tuple[str, int, int, int, int]] = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 5:
                continue
            date_str = row[0].strip()
            if len(date_str) == 10 and date_str[4] == "-" and date_str[7] == "-":
                # Steam daily wishlist CSV columns vary slightly: DateLocal,Adds,Deletes,PurchasesAndActivations,Gifts
                # or DateLocal,Game,Adds,Deletes,PurchasesAndActivations,Gifts
                offset = 1 if row[1].strip().lstrip("-").isdigit() else 2
                if len(row) >= offset + 4:
                    adds = safe_int(row[offset])
                    dels = safe_int(row[offset + 1])
                    purs = safe_int(row[offset + 2])
                    gifts = safe_int(row[offset + 3])
                    rows.append((date_str, adds, dels, purs, gifts))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Steamworks traffic & wishlist CSV exports")
    parser.add_argument("--total", required=True, help="Path to lifetime navtrafficstats CSV")
    parser.add_argument("--pre", help="Optional path to pre-launch navtrafficstats CSV")
    parser.add_argument("--post", help="Optional path to post-launch navtrafficstats CSV")
    parser.add_argument("--wl-country", help="Optional path to SteamRegionalWishlists CSV")
    parser.add_argument("--wl-daily", help="Optional path to daily SteamWishlists CSV")
    parser.add_argument("--top-n", type=int, default=15, help="Number of top countries to display (default: 15)")
    args = parser.parse_args()

    t_pages, t_feats, t_ctry = load_traffic_csv(args.total)
    tot_imp = sum(v[0] for v in t_pages.values())
    tot_vis = sum(v[1] for v in t_pages.values())
    ctry_imp = sum(v[0] for v in t_ctry.values())
    ctry_vis = sum(v[1] for v in t_ctry.values())

    print("=== 1. RECONCILIATION ===")
    print(f"TOTAL: Pages Imp={tot_imp:,}, Vis={tot_vis:,} | Countries Imp={ctry_imp:,}, Vis={ctry_vis:,} | Diff=({tot_imp - ctry_imp:,}, {tot_vis - ctry_vis:,})")

    pre_data = load_traffic_csv(args.pre) if args.pre and Path(args.pre).exists() else None
    post_data = load_traffic_csv(args.post) if args.post and Path(args.post).exists() else None
    if pre_data and post_data:
        pi = sum(v[0] for v in pre_data[0].values())
        pv = sum(v[1] for v in pre_data[0].values())
        qi = sum(v[0] for v in post_data[0].values())
        qv = sum(v[1] for v in post_data[0].values())
        print(f"PRE:   Imp={pi:,} ({pct(pi, tot_imp)}), Vis={pv:,} ({pct(pv, tot_vis)})")
        print(f"POST:  Imp={qi:,} ({pct(qi, tot_imp)}), Vis={qv:,} ({pct(qv, tot_vis)})")
        print(f"SPLIT CHECK: Diff Imp={tot_imp - (pi + qi):,}, Diff Vis={tot_vis - (pv + qv):,}")

    print("\n=== 2. TRUE CTR POOL SEPARATION ===")
    normal_i = normal_v = distorted_i = distorted_v = zero_v = no_click_i = 0
    high_ratio_i = high_ratio_v = 0
    high_ratio_items: List[str] = []

    for (cat, feat), (imp, vis) in t_feats.items():
        if cat in NON_CLICKABLE_CATEGORIES:
            no_click_i += imp
        elif imp == 0:
            zero_v += vis
        elif vis > imp:
            distorted_i += imp
            distorted_v += vis
        elif imp >= 100 and (vis / imp) > 0.50:
            high_ratio_i += imp
            high_ratio_v += vis
            high_ratio_items.append(f"{cat} > {feat} ({imp:,}/{vis:,} = {pct(vis, imp)})")
        else:
            normal_i += imp
            normal_v += vis

    print(f"1) Clean Organic CTR Pool : Imp={normal_i:,} ({pct(normal_i, tot_imp)}) | Vis={normal_v:,} ({pct(normal_v, tot_vis)}) | TRUE CTR={pct(normal_v, normal_i)}")
    if high_ratio_i:
        print(f"2) High-Ratio Special Pool: Imp={high_ratio_i:,} ({pct(high_ratio_i, tot_imp)}) | Vis={high_ratio_v:,} ({pct(high_ratio_v, tot_vis)}) | CTR={pct(high_ratio_v, high_ratio_i)}")
        for item in high_ratio_items:
            print(f"     - {item}")
    print(f"3) Distorted (Vis>Imp>0)  : Imp={distorted_i:,} ({pct(distorted_i, tot_imp)}) | Vis={distorted_v:,} ({pct(distorted_v, tot_vis)})")
    print(f"4) Zero-Impression Visits : Imp=0 | Vis={zero_v:,} ({pct(zero_v, tot_vis)})")
    print(f"5) Non-Clickable Notifs   : Imp={no_click_i:,} ({pct(no_click_i, tot_imp)}) | Vis=0")

    print("\n=== 3. TRAFFIC CATEGORIES (SORTED BY IMPRESSIONS) ===")
    for cat, (ti, tv) in sorted(t_pages.items(), key=lambda x: (-x[1][0], -x[1][1])):
        if ti == 0 and tv < 50:
            continue
        line = f"{cat:28s} | TOT: {ti:8,d} ({pct(ti, tot_imp):>6s}) / {tv:6,d} (CTR {pct(tv, ti):>7s})"
        if pre_data and post_data:
            pi, pv = pre_data[0].get(cat, [0, 0])
            qi, qv = post_data[0].get(cat, [0, 0])
            line += f" | PRE: {pi:7,d}/{pv:5,d} | POST: {qi:7,d}/{qv:5,d}"
        print(line)

    print("\n=== 4. LANGUAGE / REGIONAL MARKET IMPRESSIONS ===")
    covered_i = covered_v = 0
    for gname, codes in LANGUAGE_GROUPS.items():
        gi = sum(t_ctry.get(c, (0, 0))[0] for c in codes)
        gv = sum(t_ctry.get(c, (0, 0))[1] for c in codes)
        covered_i += gi
        covered_v += gv
        extra = ""
        if pre_data and post_data:
            gpi = sum(pre_data[2].get(c, (0, 0))[0] for c in codes)
            gqi = sum(post_data[2].get(c, (0, 0))[0] for c in codes)
            ratio = f"{gqi / gpi:.2f}x" if gpi > 0 else "-"
            extra = f" | PRE={gpi:7,d}, POST={gqi:7,d} ({ratio})"
        print(f"{gname:46s} | Imp={gi:8,d} ({pct(gi, tot_imp):>6s}) | Vis={gv:6,d} ({pct(gv, tot_vis):>6s}){extra}")
    print(f"{'Other regions':46s} | Imp={tot_imp - covered_i:8,d} ({pct(tot_imp - covered_i, tot_imp):>6s}) | Vis={tot_vis - covered_v:6,d}")

    print(f"\n=== 5. TOP {args.top_n} COUNTRIES BY IMPRESSIONS ===")
    for code, (ci, cv) in sorted(t_ctry.items(), key=lambda x: -x[1][0])[: args.top_n]:
        extra = ""
        if pre_data and post_data:
            cpi, cpv = pre_data[2].get(code, (0, 0))
            cqi, cqv = post_data[2].get(code, (0, 0))
            extra = f" | PRE={cpi:6,d}/{cpv:5,d} | POST={cqi:6,d}/{cqv:5,d}"
        print(f"{code:3s} | Imp={ci:7,d} ({pct(ci, tot_imp):>6s}) | Vis={cv:6,d} ({pct(cv, tot_vis):>6s}) | V/I={pct(cv, ci):>7s}{extra}")

    print("\n=== 6. ANOMALOUS V/I COUNTRIES (Visits>=30 and V/I>20% — Potential Bot/Proxy) ===")
    anoms = [
        (cv, ci, cv / ci * 100 if ci else 9999.0, code)
        for code, (ci, cv) in t_ctry.items()
        if cv >= 30 and (ci == 0 or cv / ci > 0.20)
    ]
    if not anoms:
        print("None detected.")
    for cv, ci, ratio, code in sorted(anoms, key=lambda x: -x[0]):
        print(f"{code:3s} | Imp={ci:6,d} | Vis={cv:6,d} | V/I={ratio:6.1f}%")

    if args.wl_country and Path(args.wl_country).exists():
        wl = load_regional_wishlists(args.wl_country)
        tot_a = sum(v[0] for v in wl.values())
        tot_d = sum(v[1] for v in wl.values())
        tot_p = sum(v[2] for v in wl.values())
        tot_g = sum(v[3] for v in wl.values())
        print(f"\n=== 7. TOP {args.top_n} WISHLIST COUNTRIES (Total Adds={tot_a:,}, Del={tot_d:,}, Pur={tot_p:,}, Bal={tot_a - tot_d - tot_p - tot_g:,}) ===")
        for c, (a, d, p, g) in sorted(wl.items(), key=lambda x: -x[1][0])[: args.top_n]:
            bal = a - d - p - g
            iso = COUNTRY_NAME_TO_ISO2.get(c)
            wl_per_k = "-"
            if iso and iso in t_ctry and t_ctry[iso][0] > 0:
                wl_per_k = f"{a / t_ctry[iso][0] * 1000:.2f}/1kImp"
            print(f"{c:22s} | Adds={a:4d} | Del={d:3d} | Pur={p:3d} | Gifts={g:2d} | Bal={bal:4d} | {wl_per_k}")

    if args.wl_daily and Path(args.wl_daily).exists():
        daily = load_daily_wishlists(args.wl_daily)
        if daily:
            tot_a = sum(r[1] for r in daily)
            tot_d = sum(r[2] for r in daily)
            tot_p = sum(r[3] for r in daily)
            peak = max(daily, key=lambda r: r[1])
            print(f"\n=== 8. DAILY WISHLIST SUMMARY ({daily[0][0]} to {daily[-1][0]}, {len(daily)} days) ===")
            print(f"Total Adds={tot_a:,} (avg {tot_a / len(daily):.1f}/d) | Deletes={tot_d:,} ({pct(tot_d, tot_a)}) | Purchases={tot_p:,} ({pct(tot_p, tot_a)})")
            print(f"Peak Add Day: {peak[0]} (+{peak[1]} adds, -{peak[2]} deletes, {peak[3]} purchases)")


if __name__ == "__main__":
    main()
