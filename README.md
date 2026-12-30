# UD4M Proposal Studio 15.2.0

설치 후 새 채팅의 + 메뉴에 스킬이 보이면 PPT · UD4M 제안서 제작을 선택하세요. 선택한 뒤에는 $ 명령을 다시 쓸 필요 없이 자료와 타입만 보내세요. ZIP 다운로드만으로는 설치되지 않습니다.

[직원용 설치 및 한 글자 사용법](PROMPT.md)

## 직원 PC 설치와 업데이트

Git과 Codex CLI가 있는 Windows에서 압축을 풀고 Setup-GitHub-Windows.cmd를 실행한다. 기존 GitHub 설치도 같은 파일을 다시 실행해 업데이트한다. 자동 업데이트를 전제로 하지 않는다. 설치 후 Codex를 완전히 종료하고 다시 열어 새 채팅에서 플러그인 스킬을 선택한다.

> $ud4m-proposal-studio:ppt C

제작에는 Python 3.10 이상과 lxml, Pillow이 필요하다. Codex 제공 환경에서 먼저 확인한다. PowerPoint에서 같은 모양을 보려면 Pretendard 글꼴을 설치한다. 별도 설치한 예전 개인용 ppt 스킬과 구분한다.

## 수동 설치

처음에는 다음 두 명령을 순서대로 실행한다.

    codex plugin marketplace add https://github.com/hslee68/ud4m-proposal-studio.git
    codex plugin add ud4m-proposal-studio@ud4m-team

기존 GitHub 설치를 갱신할 때는 다음을 실행한다.

    codex plugin marketplace upgrade ud4m-team
    codex plugin add ud4m-proposal-studio@ud4m-team
    codex plugin list --marketplace ud4m-team --json

GitHub 접근이 어려운 경우 압축을 풀어 계속 보관할 폴더에서 Install-Windows.cmd를 실행한다. 로컬 설치를 갱신하려면 기존 폴더를 백업하고 같은 경로에 새 패키지를 풀고 두 번째 설치 명령을 다시 실행한다. 동일 이름의 다른 출처가 등록되어 있으면 codex plugin marketplace list --json 으로 경로를 먼저 확인한다. 설치 방식은 한 가지만 사용한다.

## 복제 검사

plugins/ud4m-proposal-studio/skills/ppt 안에서 실행한다. A, B, B-orange, C 중 하나를 선택한다. 아래는 A 예시다.

    python scripts/template.py start A draft.pptx
    python scripts/template.py export A draft.pptx final.pptx
    python scripts/template.py check A final.pptx

start와 export 사이에 복제한 draft의 내용을 편집한다. 새 파일명을 사용한다. 출처 표지가 없는 구버전은 새 복제본에 내용을 옮긴다. 검사기는 원본 해시, 슬라이드 출처, 타입별 주요 도형, 로고, 행간과 끝장을 확인한다. 문구와 시각적 품질은 별도 검수한다. 이 검사는 플러그인 내보내기 경로에서만 적용된다. 공개 저장소에 고객 자료를 올리지 않는다.
