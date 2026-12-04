#!/usr/bin/env python3
"""Neon(Gemini)에 한 번에 붙여 넣을 프롬프트를 examples.md 에서 만든다.

사용: python3 -I neon_prompt.py <출력 prompt.md> <출력 heldout.json>

- examples.md 의 전/후 표를 읽는다. 사용자가 직접 고친 행("(사용자)" 표시)에서
  시험용 N개를 떼어 정답으로 따로 저장하고(heldout.json), 프롬프트에는 넣지 않는다.
- 나머지 행은 프롬프트에 학습 예시로 넣는다.
"""
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
HELDOUT_N = 15

FACT_CARDS = [
    ("PR 본문", "합니다체", "결제 화면에서 주문 목록이 빈 배열이면 undefined 를 읽다가 앱이 종료되던 문제를 고쳤다. 가드를 추가했고 빈 상태 문구를 보여 준다. 테스트 2건을 추가했다."),
    ("Slack 스레드 답글", "해요체", "배포가 롤백된 이유는 번들 해시가 서버가 들고 있던 값과 달랐기 때문이다. 서버 캐시 TTL 이 10분이라 그동안 이전 해시를 찾았다. 재배포해서 해결했다."),
    ("장애 회고", "다체", "알림이 늦게 간 이유는 임계치를 5분 평균으로 걸어 뒀는데 급증 구간이 3분이라 평균이 임계치를 넘지 않았기 때문이다. 1분 평균으로 바꿨다."),
    ("기획 검토 의견", "합니다체", "푸시 동의 모달을 첫 진입에 띄우면 이탈이 늘 우려가 있다. 두 번째 방문부터 노출하자고 제안한다. 근거가 될 A/B 결과는 아직 없다."),
    ("코드 리뷰 코멘트", "해요체", "같은 로직이 세 군데에 중복돼 있다. 훅 하나로 합치면 좋겠다. 호출부 5곳이 영향을 받는다."),
    ("Jira 코멘트", "합니다체", "QA 가 보고한 증상이 dev 에서 재현되지 않는다. 계정 권한 차이로 추정한다. stage 계정 정보를 요청한다."),
    ("설계 문서 문단", "다체", "캐시 무효화는 이벤트 기반과 TTL 중에서 골라야 한다. 이벤트 기반은 구현이 복잡하다. TTL 은 최대 5분까지 낡은 데이터가 보인다. 이번에는 TTL 을 쓴다."),
    ("주간 업무 정리", "합니다체", "이번 주에 검색 필터 개선을 배포했고 결제 모듈 이전 2차를 마쳤다. 번들 크기를 분석했다. 다음 주에는 3차 이전을 시작한다."),
]


def read_pairs(text):
    """(전, 후, 이유, 섹션) 목록. 2열 표는 이유가 빈 문자열."""
    pairs = []
    section = ""
    for line in text.splitlines():
        if line.startswith("#"):
            section = line.lstrip("# ").strip()
            continue
        if not line.startswith("|") or line.startswith("|---"):
            continue
        if "괜찮다고" in section or "문제 없다고" in section:
            continue
        raw = line.replace("\\|", "\x00")
        cells = [c.strip().replace("\x00", "|") for c in raw.strip().strip("|").split(" | ")]
        if len(cells) < 2 or cells[0] in ("전", "전(스킬 2차 결과)", "문장") or cells[0].startswith("전("):
            continue
        before, after = cells[0], cells[1]
        reason = cells[2] if len(cells) > 2 else ""
        if "표현으로(" in after:
            continue
        pairs.append((before, after, reason, section))
    return pairs


def main():
    out_prompt, out_heldout = Path(sys.argv[1]), Path(sys.argv[2])
    pairs = read_pairs((SKILL / "examples.md").read_text(encoding="utf-8"))
    user_rows = [i for i, p in enumerate(pairs) if "사용자" in p[2] and len(p[0]) >= 15 and "§" not in p[0]]
    step = max(1, len(user_rows) // HELDOUT_N)
    held_idx = set(user_rows[::step][:HELDOUT_N])
    held = [pairs[i] for i in sorted(held_idx)]
    train = [p for i, p in enumerate(pairs) if i not in held_idx]
    voice = (SKILL / "stages" / "5-voice.md").read_text(encoding="utf-8").split("## 기본 틀")[0]

    heldout = [{"id": f"t{n+1:02d}", "before": b, "user_after": a, "reason": r} for n, (b, a, r, _) in enumerate(held)]
    out_heldout.write_text(json.dumps(heldout, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = []
    lines.append("당신은 한국어 사내 기술 문서 교정자입니다. 아래 지침으로 세 가지 작업을 하고, 결과를 JSON 하나로만 답합니다.")
    lines.append("")
    lines.append("# 배경")
    lines.append("")
    lines.append("개발자가 쓰는 PR 본문·Slack·Jira·설계 문서에서 AI가 쓴 티가 나는 문장을 사람이 쓴 글로 고칩니다. 사실, 숫자, 코드, 고유명사는 그대로 두고 표현만 바꿉니다. 정보를 새로 지어내지 않습니다. 말투(합니다체/해요체/다체)는 원문을 따릅니다.")
    lines.append("")
    lines.append("# 목표 문체 (사용자가 직접 고쳐 쓴 문장에서 뽑은 공통점)")
    lines.append("")
    lines.append(voice.split("## 목표 문체", 1)[1].strip())
    lines.append("")
    lines.append("# 학습 예시: 사용자가 실제로 고친 전/후")
    lines.append("")
    lines.append("| 전 | 후 | 이유 |")
    lines.append("|---|---|---|")
    for b, a, r, _ in train:
        esc = lambda s: s.replace("|", "\\|")
        lines.append(f"| {esc(b)} | {esc(a)} | {esc(r)} |")
    lines.append("")
    lines.append("# 작업 1. 재작성 (시험)")
    lines.append("")
    lines.append("아래 문장 각각을 목표 문체로 고칩니다. 문장마다 서로 다른 후보 2개를 냅니다. 학습 예시에 없는 문장입니다. 앞뒤 문맥이 잘린 문장은 주어진 부분만 고칩니다.")
    lines.append("")
    for h in heldout:
        lines.append(f"- {h['id']}: {h['before']}")
    lines.append("")
    lines.append("# 작업 2. 슬롭 대 사람 글 (채굴)")
    lines.append("")
    lines.append("아래 사실 카드마다 두 글을 씁니다. (a) LLM이 쓴 것처럼 읽히는 글 3~5문장. 일부러 AI 티가 나게 쓰되 진짜 LLM 출력처럼 자연스럽게 씁니다. (b) 같은 사실로 개발자가 직접 쓴 것처럼 읽히는 글, 같은 말투. 그리고 (c) (a)에서 AI 티를 만드는 구문을 최대 5개 뽑아 유형과 이유를 적습니다. 사실 카드에 없는 내용은 더하지 않습니다.")
    lines.append("")
    for n, (genre, tone, fact) in enumerate(FACT_CARDS):
        lines.append(f"- c{n+1} ({genre}, {tone}): {fact}")
    lines.append("")
    lines.append("# 작업 3. 원칙 추출")
    lines.append("")
    lines.append("학습 예시의 전/후를 보고, 위 목표 문체 목록에 없는 고쳐 쓰기 원칙을 최대 10개 뽑습니다. 원칙마다 학습 예시에서 가져온 전/후 문장 2개를 근거로 붙입니다. 목록에 이미 있는 원칙은 다시 쓰지 않습니다.")
    lines.append("")
    lines.append("# 출력 형식")
    lines.append("")
    lines.append("설명 없이 코드 블록 하나(```json)에 아래 모양의 JSON만 냅니다. 키 이름을 바꾸지 않습니다.")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps({
        "t1": [{"id": "t01", "candidates": ["후보 1", "후보 2"]}],
        "t2": [{"id": "c1", "slop": "...", "human": "...", "tells": [{"phrase": "...", "type": "...", "why": "..."}]}],
        "t3": [{"principle": "...", "evidence": [{"before": "...", "after": "..."}]}],
    }, ensure_ascii=False, indent=2))
    lines.append("```")
    out_prompt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"train={len(train)} heldout={len(heldout)} prompt_chars={sum(len(l) for l in lines)}")


if __name__ == "__main__":
    main()
