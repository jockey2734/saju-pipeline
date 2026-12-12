"""원문 대조 유틸 — quote가 실제 원문 코퍼스에 존재하는지 확인.

용도 1: 골드셋 구축 시 인용 정확성 검증
용도 2: 모델 출력 채점 (환각 판정)
"""
import glob, os, re, sys, unicodedata

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")

WS = re.compile(r"\s+")


def norm(s: str) -> str:
    """비교용 정규화: 공백 제거 + NFC + 문장부호 통일."""
    s = unicodedata.normalize("NFC", s)
    s = WS.sub("", s)
    for a, b in [("，", ","), ("。", "."), ("；", ";"), ("：", ":"),
                 ("「", ""), ("」", ""), ("『", ""), ("』", ""),
                 ("\u3000", "")]:
        s = s.replace(a, b)
    return s


class Corpus:
    def __init__(self, path=RAW):
        self.docs = {}
        for p in glob.glob(os.path.join(path, "*.txt")):
            with open(p, encoding="utf-8", errors="ignore") as f:
                self.docs[os.path.basename(p)] = norm(f.read())

    def find(self, quote: str):
        """quote를 포함하는 원문 파일 목록. 없으면 빈 리스트 = 환각 후보."""
        q = norm(quote)
        if len(q) < 4:
            return []
        return [name for name, text in self.docs.items() if q in text]

    def exists(self, quote: str) -> bool:
        return bool(self.find(quote))


def main():
    c = Corpus()
    print(f"코퍼스: {len(c.docs)}개 문서, "
          f"{sum(len(v) for v in c.docs.values()):,}자\n")
    for q in sys.argv[1:]:
        hits = c.find(q)
        print(f"{'OK  ' if hits else 'MISS'} {q[:40]}  {hits if hits else ''}")


if __name__ == "__main__":
    main()
