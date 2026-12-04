from server import analyze_decision

candidates = ["방 A 학교 앞 원룸", "방 B 역세권 오피스텔", "방 C 외곽 빌라"]
criteria = ["월세·보증금", "통학 편의", "보안", "채광·방음", "옵션·관리"]
scores = {
    "방 A 학교 앞 원룸": [7, 9, 5, 6, 6],
    "방 B 역세권 오피스텔": [4, 8, 9, 7, 9],
    "방 C 외곽 빌라": [9, 4, 5, 8, 5],
}

scenarios = [
    ("시나리오 1 (안정적)", [40, 40, 10, 5, 5]),
    ("시나리오 2 (아슬아슬)", [35, 25, 20, 10, 10]),
    ("시나리오 3 (합 120 환산 / 보통)", [36, 24, 24, 18, 18]),
]

for title, weights in scenarios:
    res = analyze_decision(candidates, criteria, scores, weights)
    print(f"=== {title} ===")
    if res["normalized"]:
        print("안내:", res["normalization_notice"])
    print("순위:", [(r["rank"], r["candidate"], f"{r['total_score']:.2f}") for r in res["ranking"]])
    print("가장 민감한 기준:", res["most_sensitive_criterion"]["criterion"], "->", res["most_sensitive_criterion"]["description"])
    print("안정성 라벨:", res["stability_label"])
    print()