# 특집 '벤투의 전북' 작성 안내

전북현대가 2026년 12월 10일 파울루 벤투 감독을 선임했다(계약 2028년까지). 이 특집은 포지션별로 "벤투는 이 자리에 무엇을 맡겼나, 지금 전북에서는 누가 그 일을 할 수 있나"를 그린다.
조간(`issues/`)과는 따로다. 호수·지난 호 목록에 넣지 않는다.

- 순서와 게시일: `special/series.json` (11편, 하루 한 편, 집 PC가 07:30에 게시)
- 파일: `special/bento-{seq}.json`, 뷰어 주소 `?sp=bento-{seq}`
- 본보기: `special/bento-1.json`(센터백), `special/bento-2.json`(왼쪽 풀백). 블록 종류·분량·말투를 이 두 편에 맞춘다.
- 게시: 집 PC `post_special.py --due` 가 07:30에 그날 `publish_date` 파일을 에버그린에 올린다. 직접 게시하지 않는다.

## 매일 할 일 (클라우드 루틴)

1. `TZ=Asia/Seoul date +%F` 로 오늘을 확인하고 `series.json`에서 `publish_date`가 오늘인 편을 찾는다. 없거나 그 파일이 이미 있으면 끝낸다.
2. 앞 편 JSON을 처음부터 끝까지 읽는다. 앞 편 마지막 면의 "다음 편" 상자에서 약속한 내용(다시 나온다고 한 선수 등)을 이번 편에서 지킨다.
3. 취재와 계산(아래 '자료'와 '검증 규칙').
4. `/tmp/bento-{seq}.py` 같은 빌드 스크립트로 JSON을 만든다. 숫자는 손으로 옮기지 말고 계산 결과에서 바로 넣고, 핵심 숫자는 스크립트 안에서 `assert`로 다시 확인한다(bento-2를 만든 방식).
5. `python newspaper/scripts/bento_tools.py check newspaper/special/bento-{seq}.json` 통과.
6. 커밋 `feat(newspaper): 특집 '벤투의 전북' {seq}편 {part}` → main push. (새 자료 사진을 넣었다면 `newspaper/img/` 와 `img/library.json` 도)

## 한 편의 구성 (9~13면, A4 10~15쪽 분량)

1. 1면: hero(편마다 다른 사진) · 리드 기사(구체적 장면 하나로 시작) · index · odds(한눈에 보는 결론)
2. 벤투의 그 포지션: 대표팀(2018.09~2022.12)과 그 뒤 아랍에미리트에서 맡긴 일. 설계도 pitch.
3. 그 자리의 다섯 가지 일: list(항목마다 출처) + 작은 pitch 2개 + 정리 기사
4. 카타르(또는 대표팀)의 증거: FIFA 경기 보고서 숫자로 bars/table
5. 약점과 예외: 비판 기사, timeline, signal(이렇게 될까: yes/maybe/no)
6. 2026 전북 진단: 실제로 그 자리에 선 선수와 횟수, 결과 표, 90분당 표
7. 주전 확률: odds + 숫자를 매긴 방법 + 항목마다 누가 앞섰나
8~9. 선수별 전망: cutout + 기사 (확률표의 모든 선수)
10. K리그에서 찾은 벤투형: 비교 집합 규칙을 먼저 쓰고 scatter(`axes`로 축 범위 지정) + cutout 3 + list
11. 조합과 다음 편: 시나리오(1면 확률과 같은 숫자), 벤투의 취향대로라면 pitch, 지켜볼 날 timeline, 퀴즈 3문항, 다음 편 상자, 출처 모음(8개 이상)

골키퍼 편은 같은 틀에서 빌드업(발밑)·스위퍼 역할로 바꾼다. 11편 '벤투의 베스트 11'은 1~10편의 확률을 모아 한 팀을 그리는 종합편이다: 포지션별 1순위와 그 확률, 대안, 영입이 필요한 자리 순위, 시리즈에서 바뀐 판단(새 영입 보도 등), 출처 모음. 새 분석보다 정리가 중심이다.

## 표기

- `special`: `{"key":"bento","name":"벤투의 전북","seq":N,"total":11,"part":"…","ear":"전북현대 특집 / 포지션별 전망","tagline":"BENTO'S JEONBUK"}`
- `post_title`: `[특집] 벤투의 전북 N/11 - {part}` (부제목 없음), `publish_date`: 게시일, `date`: 게시일, `no`: `bento-N`
- `strip`: `["특집 · 벤투의 전북", "N편 {part}", "다음 편 · {다음 part}"]`, `folio`: `벤투의 전북 · N편 {part}`
- 선수 사진: 전북 선수 `player:{K리그 id}` → `https://jbhd-upload-file.s3.ap-northeast-2.amazonaws.com/images/player/2026/{id}.png` (credit "사진 전북현대 공식 선수 프로필"), 다른 팀 선수 `kl:{id}` → `https://d2tfp74nsbbrkr.cloudfront.net/v1/player/2026/{팀코드}/player_{id}.png` (credit "사진 K리그 공식 선수 프로필"). 주소가 200으로 열리는지 확인한다. 선수 id·생년·키는 `player_report/data/players/*.json`.
- 1면 사진: 편마다 다르게. 위키미디어 공용에서 저작권(CC BY/BY-SA/CC0)과 찍힌 날짜·장면을 확인하고 `newspaper/img/`에 webp로 저장해 `img/library.json`에 등록한 뒤 그 key를 쓴다. 사진 설명에는 확인된 것만 쓴다(예: 골 장면이라는 근거가 없으면 '바레인전의 김진수'까지만). 마땅한 사진이 없으면 `img/bento.webp`나 경기장 사진을 쓰되 앞 편과 같은 것은 피한다.
- **움직여야 더 잘 이해되는 그림은 움직이게 그린다. pitch 그림은 선수 이동(`fx, fy`)이 먼저, 그다음 `arrows`가 적힌 순서대로 공이 날아가며 저절로 움직인다(사용자 요청 2026-12-24).** 패스 순서, 선수가 자리를 옮기는 일, 압박·침투·전환처럼 '순서와 방향'이 요점인 설명은 멈춘 배치만 두지 말고 선수 이동(`fx, fy`)과 화살표(`arrows`)를 넣어 움직임으로 보여 준다. 숫자·구역·이름표만 보여 주는 그림은 억지로 움직이지 않는다.
- 문체: 짧은 평서문. 자극적인 제목 금지. "편집부 전망"임을 확률마다 밝힌다. 'jeonbuk-lineup', '미리보기', 풋볼매니저(FM) 자료는 절대 쓰지 않는다.

## 자료

- 전북 경기별 실제 자리: `python newspaper/scripts/bento_tools.py positions` (전반전 패스 평균 위치, x는 우리 골문에서 m, y는 왼쪽 터치라인에서 m). 자동 이름표(LB/CB/DM…)는 틀릴 수 있으니 경기 줄을 보고 센다.
- 리그 비교 후보: `bento_tools.py fotmob --pos {series.json의 fotmob_pos} --min 800` → 영문 이름을 포털 한글 이름에 맞춰 `[["이름","팀 팀"], …]` 파일을 만들고 `bento_tools.py leagueset --names 파일 --min 1000 --out /tmp/set.json`.
  자료 파일은 `special/data/kleague_portal_2026.json`(K리그 데이터포털), `special/data/fotmob_2026.json`(FotMob). 시즌 중 이적한 선수는 두 팀 줄을 합친다. 같은 이름의 다른 선수를 섞지 않는다.
- 벤투호 A매치 출전: 대한축구협회 기록실 `https://www.kfa.or.kr/archive/player_record.php?search_val={이름}` → `act=detail_view&player_idx={id}`. 2018-09-01~2022-12-31, U-23·올림픽·아시안게임 제외.
- 카타르 월드컵 FIFA 경기 보고서(PDF): 우루과이 `report_133008.pdf`, 가나 `report_133024.pdf`, 포르투갈 `report_133040.pdf` (`https://www.fifatrainingcentre.com/media/native/world-cup-2022/`). 브라질전은 같은 시리즈에서 찾는다. 'In Possession - Distributions', 'Physical Data', 'Crosses', 'Line Breaks', 'Out of Possession' 표에서 선수 줄을 읽는다.
- **벤투 본인의 설명(사용자 요청 2026-12-18, 5편부터 반드시 참고)**: `special/data/bento_interview_2025.md`. 2025년 페어포인트 인터뷰(1시간 46분)를 시간대별로 간추린 것이다. 매 편 그 포지션에 해당하는 대목을 찾아 '벤투의 그 포지션'과 '다섯 가지 일' 면에 쓰고, 출처에 영상 주소와 시각을 단다. 직접 인용하지 않고 풀어 쓴다. 전북에 오기 전에 한 말이므로 전북 선수 이야기처럼 쓰지 않는다. 앞 편에 쓴 대목은 되풀이하지 않는다. 해당 대목이 적은 포지션은 억지로 늘리지 않는다.
- 벤투의 말·전술 분석: 기사 원문을 열어 문장과 말한 날짜를 확인한다(기자회견, 명단 발표, 인터뷰). 아랍에미리트 시절(2023~2025.03)도 찾는다.
- 전북 소식: 이적·영입 보도는 매체와 날짜를 함께 쓴다. N팀 영입도 찾는다. 구단 뉴스 hyundai-motorsfc.com/media/news.

## 검증 규칙 (1·2편 검토에서 나온 것)

1. 선수의 시즌 기록을 쓰기 전에 경기마다 실제로 선 자리를 확인한다. 다른 자리에서 뛴 시간이 섞였으면 표에 `*`와 설명을 단다.
2. 조합·짝 기록은 실제로 나란히 선 경기로 센다.
3. 리그 비교 집합은 규칙(FotMob 주 포지션 + 포털 1,000분)을 본문에 쓰고 인원수를 맞춘다. 순위는 그 집합 안의 순위로 쓴다.
4. 인용은 원문을 열어 확인하고 '언제, 어디서' 한 말인지 쓴다. 기자가 쓴 분석을 선수·감독의 말처럼 쓰지 않는다.
5. 모든 수치는 출처(데이터포털, FIFA 보고서, 협회 기록)와 맞춘다. 확인하지 못한 문장은 지운다. 추정(예: 계약, 생일 계산)은 공식 페이지가 있으면 그것으로 바꾼다.
6. 확률: 1면 odds, 확률 면, 시나리오의 숫자가 서로 같아야 한다. 한 자리면 합계 100%, 두 자리(센터백 등)면 200%. '새 영입' 몫은 이유를 쓴다.
7. 다음 편 상자에서 아직 확인하지 않은 선수 이름을 약속하지 않는다.
8. 앞 편들과 같은 문장·같은 사진·같은 그림을 되풀이하지 않는다. 앞 편에서 다룬 선수가 다시 나오면 앞 편을 짧게 가리키고 이번 포지션의 기록으로 쓴다.

## 실패했을 때

파일을 만들지 못했으면 휴대폰 알림(PushNotification)을 한 번 보낸다: `[벤투의 전북] N편 작성 실패 - 이유`. 정상이면 알림을 보내지 않는다. 틀린 내용을 내보내는 것보다 늦는 것이 낫다. 집 PC는 07:30부터 3시간 동안 파일을 기다린다.

## 특별호 '벤투 축구 해설서' (bento-book.json)

연재 11편과 따로인 크리스마스 특별호다. 2026-12-24 07:30에 집 PC가 10편과 함께 올린다(파일의 `publish_date`). 매일 도는 특집 루틴은 이 파일을 만들거나 고치지 않는다.
벤투 인터뷰와 코스타 수석코치 인터뷰(둘 다 페어포인트), FIFA 경기 보고서로 벤투 축구의 원리를 열한 장으로 풀었다. 내용은 `newspaper/scripts/bento_book/`의 파이썬 파일에 있고 `build.py`로 다시 만든다. `special.label`("크리스마스 특별호")이 있으면 뷰어·게시 글·검사가 '1/11' 대신 그 이름을 쓴다.

**10편을 쓰는 날(12월 24일)에만 한 가지를 더 한다.** 특별호 11장의 표 "'벤투의 전북' 열한 편이 본 자리"는 각 편 파일의 확률 블록에서 위 세 명을 읽어 채운다. 10편을 다 쓰고 검사까지 통과한 뒤 아래를 돌려 특별호에 5~10편의 결론을 넣고 함께 커밋한다(11편 줄은 "12월 25일에 나온다"로 남는다). 특별호의 다른 내용은 손대지 않는다. 검사가 실패하면 `bento-book.json`을 되돌리고(`git checkout -- newspaper/special/bento-book.json`) 10편만 올린다.

```
cd newspaper/scripts/bento_book && python build.py ../../special/bento-book.json
cd ../.. && python scripts/bento_tools.py check special/bento-book.json
```
