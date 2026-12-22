# 칼럼 '알고 보면 쉬운 축구' 작성 안내

중계나 기사에서 자주 듣지만 뜻을 물어보기는 애매한 축구 말을 하루에 하나씩 푼다. 읽는 사람은 전북현대 팬이고, 전술 용어를 모른다고 생각하고 쓴다.
조간(`issues/`)이나 특집 '벤투의 전북'과는 따로다. 특집 뷰어(`?sp=easy-N`)를 빌려 쓸 뿐이다.

- 본보기: `special/easy-1.json`(6번 자리, 8번 자리), `special/easy-2.json`(하프 스페이스). 만든 스크립트는 `scripts/easy_numbers.py`·`easy_numbers_pages.py`, `scripts/easy_halfspace.py`·`easy_halfspace_pages.py`. 말투·분량·그림 쓰는 법을 이 두 편에 맞춘다.
- 주제 목록: `special/easy-series.json`
- 게시: 집 PC가 매일 10:00에 `publish_date`가 오늘인 편을 에버그린 **팁/정보**에 올린다. 직접 게시하지 않는다.

## 매일 할 일 (클라우드 루틴, 03:00 KST)

1. `cd newspaper && python scripts/easy_tools.py next` → 이번에 쓸 편(`seq`, `publish_date`, `topic`). `"write": false`면 아무것도 하지 않고 끝낸다. 하루에 한 편만 쓴다.
2. 앞 편 JSON 두 개를 끝까지 읽는다. `python scripts/easy_tools.py done`으로 이미 다룬 주제를 본다. 앞 편에서 설명한 말은 "N편에서 다뤘다"로 짧게 가리키고 되풀이하지 않는다.
3. 취재와 계산(아래 '자료', '검증 규칙').
4. `scripts/easy_ep/easy_{seq}.py`에 빌드 스크립트를 쓴다(2편 스크립트처럼 `import easy_numbers as E`로 도구를 같이 쓴다). 맨 위에 `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`를 둔다. 숫자는 손으로 옮기지 않고 스크립트에서 계산해 넣고, 핵심 숫자는 `assert`로 다시 확인한다. `python scripts/easy_ep/easy_{seq}.py special/easy-{seq}.json`
5. `python scripts/bento_tools.py check special/easy-{seq}.json` 통과.
6. 커밋: `special/easy-{seq}.json`, `scripts/easy_ep/easy_{seq}.py`, (새 주제를 적었다면) `special/easy-series.json`, (새 얼굴 사진을 넣었다면) `img/faces/`. 메시지 `feat(newspaper): 칼럼 '알고 보면 쉬운 축구' {seq}편 {part}` → main push.

## 표기 (검사기가 확인한다)

```
"no": "easy-{seq}", "date": 게시일, "publish_date": 게시일,
"post_title": "[알고보면 쉬운 축구 시리즈] {seq}편 - {title}",
"special": {"key": "easy", "kind": "칼럼", "category": "팁/정보", "name": "알고 보면 쉬운 축구",
            "seq": N, "total": N, "label": "N편", "part": "주제 이름",
            "title_tag": "알고보면 쉬운 축구 시리즈", "title": "…가 대체 뭔데?", "post_at": "10:00", "fit": true,
            "ear": "전북현대 칼럼 / 주제", "tagline": "영문 한 줄"}
```

- `title`은 "{주제}가 대체 뭔데?", "{주제}가 대체 어딘데?"처럼 묻는 말로 쓴다. 자극적인 제목 금지.
- `heights`는 넣지 않는다. `fit: true`면 집 PC가 올릴 때 높이를 잰다.
- `strip`: `["칼럼 · 알고 보면 쉬운 축구", "N편 · {part}", "한 줄 소개"]`, 각 면 `folio`: `알고 보면 쉬운 축구 · {tab}`.
- 'jeonbuk-lineup'이라는 이름, 풋볼매니저(FM) 자료, '미리보기'라는 말은 절대 쓰지 않는다.

## 한 편의 구성 (9~12면)

1. 1면: hero(편마다 다른 사진, `img/library.json`에서 앞 편에 안 쓴 것) · 리드 기사(중계에서 들을 법한 한 장면으로 시작) · index · 그 말을 한 장으로 보여 주는 그림 · '30초 요약' 표
2. 뜻: 어디·무엇을 가리키는 말인가. 말의 유래(timeline), 비슷한 말과 헷갈리는 말(box)
3~4. 왜 쓰나: 장점과 약점을 그림으로. 한 면에 작은 그림 2~3개
5~6. 어떻게 하나: 누가 어떻게 움직이는지, 세계의 대표 선수·팀
7. 2026 전북은: 부가기록 좌표로 직접 센 숫자(그림 + bars + 표). 상대 팀 숫자와 나란히 놓는다
8. 전북에서 이 일을 가장 많이 한 선수: cutout 3개(span 4) + 표 + 얼굴 넣은 그림
9. 중계에서 이렇게 들린다(해설 말투 예시 list) · 경기 볼 때 보는 법(box)
10. 정리 표 · 퀴즈 3문항 · 다음 편 상자 · 출처 모음(`kicker: "출처"`, 8개 이상)

사용자가 정한 기준(2026-12-22):

- **그림이 먼저다.** 숫자와 선수 이름만 나열하지 않는다. 포메이션·경기장 그림은 세로 방향(`"vertical": true`, 아래 골키퍼, 위 공격수)으로 그리고 선수 얼굴 사진을 넣는다.
- **세계의 대표 선수는 그 말의 상징으로 고른다.** 요즘 익숙한 선수가 아니라 그 역할·개념을 대표하는 선수(1편에서 7번 자리에 손흥민을 넣었다가 고쳤다).
- **2026 전북의 대표 선수는 기록으로 고른다.** 직접 센 숫자에서 1위인 선수를 쓰고 기준을 본문에 적는다.
- **역대 전북의 대표 선수**는 구단·연맹 기록이나 기사로 그 역할이 확인되는 선수만 쓴다. 확인할 자료가 없으면 고르지 않고, 왜 못 골랐는지 쓰고 댓글로 이름을 받는다(2편).
- 문체: 짧은 평서문, 쉬운 말. 전문 용어는 처음 나올 때 풀어 쓴다. 편집부가 센 숫자는 "편집부 계산"이라고 밝히고 기준(구역, 무엇을 셌는지)을 캡션에 적는다.

## 그림 (pitch 블록)

좌표: x 0(우리 골문)~100(상대 골문), y 0(왼쪽)~64(오른쪽). 2편의 `vp`, `pl`, `opp`(easy_halfspace.py)를 그대로 가져다 쓴다.

- `players`: `{x, y, t(동그라미 안 글자), n(이름), s("hot" 금색 / "sub" 파랑 / "opp" 상대), image(사진 키), fx, fy(여기서 움직여 왔다는 점선)}`
- `arrows`: `{x1, y1, x2, y2, s("hot" 또는 다른 값)}` · `notes`: `{x, y, t, s, big}` 글자 · `lanes`: 다섯 줄 색칠 5개 값(`"hot"`/`"sub"`/`"dim"`/`""`), `lane_from`: 색칠을 시작할 x
- 사진이 있는 선수는 y를 7~57 안에 둔다. 선수끼리 x·y가 9 이상 떨어져야 겹치지 않는다.
- cutout은 span 4로 세 개를 나란히 놓는다(span 3은 한 줄에 서지 않는다).
- 뷰어(`js/paper.js`)는 고치지 않는다. 지금 있는 블록(hero, article, index, figs, pitch, list, table, bars, timeline, signal, cutout, scatter, box, quiz, photo, quote)으로만 만든다.

사진:

- 전북 선수: `player:{K리그 id}` (easy_numbers.py의 `PLAYERS`, `ASSETS`. 없는 선수는 2편처럼 더한다. id와 등번호는 `player_report/data/players/*.json`). 주소가 200으로 열리는지 확인한다.
- 세계·역대 선수 얼굴: `face:{이름}` (`img/faces/faces.json`에 있는 선수). 새로 넣으려면 위키미디어 공용에서 자유 라이선스(CC BY, CC BY-SA, CC0)와 작가를 확인하고, 얼굴을 정사각형 webp(240px)로 잘라 `img/faces/`에 두고 `faces.json`에 `src, artist, license, page`를 적는다. 확인이 안 되면 사진 없이 이름만 쓴다.

## 자료

- **2026 전북 경기 기록**: `from easy_tools import events, lane`. 리그 38경기의 모든 이벤트를 공격 방향에 맞춰 돌려서 준다(두 팀 모두). 코드 뜻은 `easy_tools.events` 설명과 `season_player.CODE`. 2편은 이것으로 상대 1/3(x ≥ 66.7)의 패스를 다섯 줄로 나눠 셌다.
- 선수별 출전 시간과 시즌 합계: `special/data/kleague_portal_2026.json`(`columns`는 이름→칸 번호 dict, `rows`는 줄). 90분당 숫자는 이 출전 시간으로 나눈다.
- 벤투의 전북 1~11편(`special/bento-*.json`)에서 이미 확인한 숫자는 다시 써도 된다(몇 편인지 밝힌다).
- 규칙: 국제축구평의회(IFAB) 경기 규칙 `https://www.theifab.com/laws/latest/`. 기록: K리그 데이터포털, 대한축구협회, FIFA, UEFA, 각 리그·구단 공식 홈페이지.
- 말의 유래와 전술 설명: 원문을 열어 확인한다(슈필페어라거룽, 리그 공식 홈페이지의 해설 기사, 감독 본인 인터뷰 등). 위키백과는 출처로 쓰지 않고 거기 달린 원문을 찾아 연다.

## 검증 규칙

1. 사실 하나에 출처 하나. 원문을 직접 열어 문장을 확인한 것만 쓴다. 열리지 않거나 확인하지 못한 문장은 지운다. 틀린 내용을 내보내지 않는 것이 분량보다 먼저다.
2. 누가 한 말은 '언제, 어디서'를 확인하고 풀어서 쓴다. "~라고 전해진다" 식으로 출처 없는 일화를 넣지 않는다.
3. 선수의 기록(골, 도움, 수상, 등번호)은 리그·구단·협회 공식 페이지로 확인한다.
4. 편집부가 센 숫자는 기준을 캡션에 쓰고, 합계가 맞는지(부분의 합 = 전체) `assert`로 확인한다. 전북과 상대를 같은 기준으로 센다.
5. 자료로 답할 수 없는 것은 억지로 숫자를 만들지 않는다. "이 자료로는 알 수 없다"고 쓴다.
6. 다음 편 상자에는 `easy-series.json`의 다음 주제 이름만 쓴다. 내용을 약속하지 않는다.
7. 현역 선수의 소속·등번호처럼 바뀌는 사실은 2026년 12월 기준으로 다시 확인한다.

## 주제 고르기 (목록이 비었을 때)

중계·기사에 자주 나오는데 따로 설명해 주지 않는 말을 고른다. 이미 나온 주제(`easy_tools.py done`)와 겹치지 않아야 하고, 그림으로 설명할 수 있어야 한다. 정한 주제 다섯 개를 `easy-series.json`의 `topics` 끝에 `{"part", "hint"}`로 적고 함께 커밋한다. 시사 논란, 특정 선수·감독 비판, 이적 소문은 이 칼럼의 주제가 아니다.

## 실패했을 때

파일을 만들지 못했으면 휴대폰 알림(PushNotification)을 한 번 보낸다: `[쉬운 축구] N편 작성 실패 - 이유`. 정상이면 알림을 보내지 않는다. 늦는 것이 틀린 것보다 낫다. 그날 파일이 없으면 집 PC는 올리지 않고, 다음 날 루틴이 그 편을 다시 쓴다.
