# UD4M Proposal Studio 14.0.1
사내 배포용 · UD4M PPT 01 v14 · Codex

## 어떤 경로를 쓰면 되나요?

- 회사 플러그인 목록에 이미 보이면 **1**만 진행하세요.
- 아직 사내 게시 전이고 개별 PC에서 쓰려면 **2**를 따르세요.
- 관리자는 **3** 또는 **4** 중 하나를 선택하세요. 동일한 플러그인을 여러 경로로 중복 등록하지 마세요.

## 1. 직원이 회사 목록에서 설치하기

회사 계정으로 대상 워크스페이스에 로그인합니다. 플러그인 디렉터리에서 회사 이름을 선택하고 **UD4M Proposal Studio**를 검색해 Install을 누릅니다. 새 Codex 채팅에서 /ppt로 검색해 PPT · UD4M 제안서 제작을 선택하고 제안서 원고를 첨부하세요. 회사 목록에서 설치했다면 로컬 ZIP은 필요 없습니다.

> UD4M Proposal Studio로 첨부 자료를 Type C 연구 제안서로 만들어 줘. 원문 예산과 기간을 유지하고 편집 가능한 PPTX로 저장해 줘. 행간과 마지막 문의 장도 검사해 줘.

Type A는 산업 제안서, B는 발표용, C는 연구 제안서입니다. B의 주황색 변형도 포함합니다. 자료가 부족하면 확인할 사항을 따로 표시하도록 요청하세요. 고객 자료는 회사의 정보보호 기준에 따라 사용하세요.

## 2. 직원이 Windows에 직접 설치하기

1. Codex CLI가 설치된 PC에서 PowerShell로 `codex plugin add --help`를 실행해 지원 여부를 확인합니다. 명령을 찾을 수 없으면 사내 IT 담당자에게 CLI 설치를 요청하거나 1번을 사용하세요.
2. ZIP을 로컬의 짧은 고정 경로에 모두 풉니다. 예를 들어 사용자 폴더 아래에 ud4m-team 폴더를 두세요. 네트워크 공유나 ZIP 내부에서 바로 실행하지 마세요.
3. ud4m-team 안에 .agents와 plugins가 함께 있는지 확인합니다. **Install-Windows.cmd**를 더블클릭하세요. 회사 정책으로 차단되면 IT 담당자에게 요청하세요. 이 파일은 현재 사용자의 Codex에 로컬 목록과 플러그인을 추가합니다. 원고나 결과물을 외부에 게시하지 않습니다.
4. Installed 표시를 확인하고 Codex를 다시 시작합니다. 새 채팅에서 플러그인을 선택합니다. 설치 후 원본 폴더를 이동하거나 지우지 마세요.

터미널을 선호하면 ud4m-team 폴더에서 아래 명령을 실행해도 됩니다. macOS에서도 해당 CLI를 사용할 수 있으면 같은 명령을 사용하세요.

```sh
codex plugin marketplace add .
codex plugin add ud4m-proposal-studio@ud4m-team
codex plugin list --marketplace ud4m-team --json
```

목록에 version 14.0.1, installed true, enabled true가 표시되면 설치된 상태입니다. 이미 등록된 목록이면 첫 명령을 생략하세요. 다른 경로의 동명 목록이 있으면 먼저 `codex plugin marketplace list`로 경로를 확인하세요. 기존 독립 스킬과 중복되는 경우 플러그인의 이름을 명시해 선택하고 동작을 확인한 다음 기존 스킬만 비활성화하세요.

## 3. 관리자 직접 게시

워크스페이스 관리자 권한과 조직의 게시 허용 설정이 필요합니다. 2번으로 로컬 플러그인을 추가한 뒤 회사 워크스페이스에서 [플러그인 디렉터리](https://chatgpt.com/plugins)를 열고 **Personal → UD4M Proposal Studio → ⋯ → Publish**를 선택합니다. 접근할 역할을 지정하고 게시합니다. 회사 워크스페이스 안에서만 공유하세요. Personal에 로컬 항목이 보이지 않거나 게시 메뉴가 없으면 로그인 계정과 관리자 권한, 조직 설정을 확인하세요. GitHub 연동이 허용된 경우 4번도 가능합니다.

## 4. 관리자 GitHub 등록 및 업데이트

1. 사내 승인된 **비공개 GitHub 저장소**를 준비합니다. 압축을 푼 ud4m-team 내부의 **.agents/** 와 **plugins/** 두 폴더를 저장소 루트에 커밋합니다. 숨김 폴더가 빠지지 않도록 합니다. ZIP 자체나 직원이 작성한 제안서는 올리지 않습니다.
2. 저장소에 접근 가능한 GitHub 계정으로 **Admin → Plugins → Add → Import marketplace**를 엽니다.
3. Source에 저장소 URL만 넣습니다. 저장소 최상위에 .agents가 있으면 Path는 공란입니다. ud4m-team 폴더 자체를 올렸다면 Path에 ud4m-team을 입력합니다. 브랜치를 지정하거나 기본 브랜치를 사용합니다.
4. Import marketplace를 누르고 GitHub 접근을 승인합니다. Import results에서 성공 여부를 확인합니다. Installation policy에서 필요한 역할에 **Available**을 설정하면 직원이 직접 설치할 수 있습니다. 기본 설치하려면 해당 역할에 **Installed**를 선택합니다.
5. 일반 직원 계정 하나로 목록과 설치를 확인하고 예시 자료로 편집 가능한 PPTX, 마지막 장, 행간을 확인한 뒤 배포하세요. 새 버전은 같은 이름을 유지하고 .codex-plugin/plugin.json의 version을 올려 커밋합니다. 브랜치 기반 자동 동기화 결과와 실제 설치 버전을 확인합니다. 고정 커밋은 자동으로 다음 버전을 가리키지 않습니다.

## 검수와 제거

템플릿과 검사 스크립트를 포함합니다. PPTX 생성용 도구, Python 3.9 이상과 lxml, Pretendard 글꼴은 별도 환경 의존성입니다. 세부 검수는 해당 도구를 사용할 수 있는 Codex 환경에서 진행하세요. 글꼴이 없으면 PowerPoint의 줄바꿈이 달라질 수 있습니다. 로컬 설치가 다른 PC에 자동 복제되지는 않습니다.

직접 설치한 경우 다음 명령으로 제거합니다. 두 번째 명령은 ud4m-team 목록 자체가 더 이상 필요 없을 때만 실행하세요.

```sh
codex plugin remove ud4m-proposal-studio@ud4m-team
codex plugin marketplace remove ud4m-team
```

[공식 플러그인 제작과 게시](https://developers.openai.com/codex/plugins/build) · [관리자 GitHub 가져오기](https://learn.chatgpt.com/docs/enterprise/plugin-management) · [직원 플러그인 설치](https://learn.chatgpt.com/docs/plugins)
