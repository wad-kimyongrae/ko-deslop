#!/usr/bin/env python3
"""ko-deslop 단계별 후보 탐지. 사용: python3 -I scan.py <파일> [--stage words|sentences|notation|all] [--limit N]
코드 블록, 표, 인용, 제목 줄은 건너뛴다. 탐지만 하고 고치지 않는다. 판정은 문장 전체로 한다."""
import re, sys

STAGES = {
 'words': [
  ('분석 동사', r'드러[난나]|드러났|짚[어은는고]|가릅니다|가른다|가려[낸내]|좁혀|좁힌|좁히[다고]|뽑아[냅낸내]|읽어[낸내]|끌어올|풀어[내낸]|포착|확인된다|밝혀진다|시사한다'),
  ('비유', r'초록불|빨간불|천장|죽는|죽는다|깨져|깨진|깨지'),
  ('물리·승부 비유 동사', r'얹[고어은는]|덮을|덮고|깔아|이기[도다기]|이긴다|이겨|싸움|승자|패자|박히|박혀|조용(히|했|한)'),
  ('은유 동사·명사', r'갈래|(두|세|네|다른|양|여러) 길(?!이|게|어)|갈아 태|튕겼|튕긴|꼬여|꼬인|함정|삼키|삼킨|갈라주|(?<!헷)갈린|(?<!헷)갈리|밀린|밀려|묶인|세 벌|한 벌|한 겹|물음'),
  ('자기 보증', r'정직하게|솔직히|분명히|명확히|사실상|(?:^|\s)사실 |실제로 '),
  ('추상 형용사', r'지속\s?가능한|혁신적|효율적|명확한|체계적|핵심적|효과적(?!인지)|원활한|강력한|직관적|견고한|탄탄한'),
  ('결산어', r'결론적으로|요컨대|종합하면|정리하면|한 마디로'),
  ('불분명한 지시어', r'이 결과가|이건 |남의 |그 안의'),
  ('음차·직번역', r'스큐|폴백|디그레이드|페이로드|드리프트|프로브|(?<![가-힣])재?배선|밀폐화|오렌더|(?<![가-힣A-Za-z])축(?=이|을|은|는|으로|의|에|별|\\s|$)|단언|변이 검증'),
  ('맨 상태 명사', r'\b[1-5]\d\d (이|가) 났|\b[1-5]\d\d 으로 실패'),
 ],
 'sentences': [
  ('부정-대조', r'아니라 |아니고 |이 아닌 '),
  ('핵심은', r'핵심은|핵심이다|핵심이에요|중요한 건|중요한 것은'),
  ('것이다 클로징', r'[한인된는던] 것(입니다|이다|이에요|이죠|이지요)[.\s*]*$'),
  ('그치지·멈추지', r'(그치지|멈추지|머물지) 않|[을를] 넘어(서)? '),
  ('단 하나 강조', r'(단|딱|오직) 하나(였|입니다|이다|이에요|뿐)|(목표|특징|원인|이유|차이)[은는] 하나(였|입니다|이다|이에요)'),
  ('뿐이다 대조', r'[이가]?뿐(이다|입니다|이에요)[.\s*]*$'),
  ('권유 어미', r'편이 (낫|좋)|좋겠(다|습니다|어요|네요)|권장(한다|합니다|해요)'),
  ('도입 포장', r'여기에 하나가 더|한 가지 더|한 가지 짚|그런데 .{0,12}(이렇다|다음과 같다)|즉 '),
  ('대시 연결', r'[가-힣\)`] ?[—–] ?[가-힣A-Za-z`]'),
  ('끊기 의심', None),
 ],
 'notation': [
  ('내부 참조 번호', r'§\s?\d|\b\d+\.\d+(\.\d+)?\s*(절|항)|게이트\s?#\d|기준\s?\d|\bFR-\d|\bQ\d+\b'),
  ('콜론으로 끝맺음', r'[가-힣\)]:\s*$'),
  ('콜론 공개', r'^(결론|요약|핵심|정리)\s?:'),
  ('슬래시 나열', r'`[^`]+`/`[^`]+`|[가-힣]/[가-힣]'),
  ('가운뎃점 나열', r'[가-힣A-Za-z0-9]·[가-힣A-Za-z0-9]'),
  ('수치·단위 괄호', r'\(\s*\d+(\.\d+)?\s*(s|ms|초|분|KB|MB|건|개|스텝|회)[^)]*\)'),
  ('굵게 3개 이상', r'(\*\*[^*]+\*\*.*){3,}'),
 ],
}

# 기술 용어로 굳어 비유가 아닌 말. 매칭 전에 지운다.
TECH_TERMS = re.compile(r'덮어쓰[는기고다]|덮어쓴|덮어써|덮어쓸|덮어씌|오버라이드')
CODE_SPAN = re.compile(r'`[^`]*`')

def clean(line):
    return TECH_TERMS.sub('', CODE_SPAN.sub('코드', line))

def body_lines(path):
    inc = False
    for no, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = raw.rstrip('\n')
        s = line.strip()
        if s.startswith('```'):
            inc = not inc; continue
        if inc or not s or s.startswith(('|', '>', '#', '---')):
            continue
        yield no, s

HEADING_NUM = re.compile(r'^#+\s*(§\s?\d|\d+(\.\d+)+\s)')

def heading_hits(path):
    inc = False
    for no, raw in enumerate(open(path, encoding='utf-8'), 1):
        s = raw.strip()
        if s.startswith('```'):
            inc = not inc; continue
        if not inc and HEADING_NUM.match(s):
            yield no, s

def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); return
    path = args[0]
    stage = 'all'; limit = 12
    if '--stage' in args: stage = args[args.index('--stage') + 1]
    if '--limit' in args: limit = int(args[args.index('--limit') + 1])
    lines = list(body_lines(path))
    for st, rules in STAGES.items():
        if stage not in ('all', st): continue
        print(f'\n===== {st} =====')
        for name, rx in rules:
            hits = []
            if rx is None:
                run = []
                for no, l in lines:
                    short = len(l) < 45 and l.endswith(('다.', '요.', '다', '요'))
                    run = run + [(no, l)] if short else []
                    if len(run) == 3: hits.append((run[0][0], ' / '.join(x[1] for x in run)))
            else:
                r = re.compile(rx)
                hits = [(no, l) for no, l in lines if r.search(clean(l))]
            if hits:
                print(f'\n[{name}] {len(hits)}건')
                for no, l in hits[:limit]:
                    print(f'  {no}: {l[:130]}')
                if len(hits) > limit: print(f'  ... 외 {len(hits) - limit}건')
    if stage in ('all', 'notation'):
        hh = list(heading_hits(path))
        if hh:
            print(f'\n[제목의 절 번호] {len(hh)}건')
            for no, l in hh[:limit]:
                print(f'  {no}: {l[:130]}')
    print('\n===== document (수동) =====\n문서 검수는 stages/4-document.md 의 체크리스트로 직접 한다.')

if __name__ == '__main__':
    main()
