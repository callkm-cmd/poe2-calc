# PoE2 커런시 자동계산기 (GitHub Pages + 자동 시세 갱신)

아이폰 화면에 맞춰 제작된 Path of Exile 2 커런시 자동계산기입니다.
**GitHub Actions**가 매시간 `poe.ninja`에서 최신 리그 시세를 받아 `data/prices.json`을 자동으로 업데이트하므로, 별도 서버 비용 없이 아이폰에서 항상 최신 시세로 환산할 수 있습니다.

## 3분 배포 방법 (GitHub Pages)

1. **GitHub 새 저장소(Repository) 만들기**
   - [github.com/new](https://github.com/new)에서 Public 저장소 생성 (예: `poe2-calc`)
2. **파일 업로드**
   - 이 압축 파일의 내용물(`index.html`, `manifest.json`, `data/`, `scripts/`, `.github/`)을 저장소 최상단에 그대로 업로드합니다.
   - *(웹에서 업로드 시 숨김 폴더 `.github`가 안 보이면 git push를 사용하거나, GitHub 웹에서 `Add file → Create new file`로 `.github/workflows/update-prices.yml` 경로를 직접 입력해 붙여넣으세요.)*
3. **GitHub Pages 켜기**
   - 저장소 상단 **Settings → Pages**
   - **Build and deployment → Source**를 `Deploy from a branch`, Branch를 `main` / `/ (root)`로 선택 후 **Save**
   - 1~2분 뒤 `https://<내아이디>.github.io/<저장소이름>/` 주소로 접속 가능!
4. **시세 자동 갱신(GitHub Actions) 권한 확인**
   - 저장소 상단 **Settings → Actions → General → Workflow permissions**에서 **Read and write permissions** 선택 후 Save
   - **Actions** 탭 → **Update PoE2 Currency Prices** → **Run workflow**를 한 번 누르면 즉시 최신 시세가 반영되고, 이후 매시간 자동 갱신됩니다.
5. **아이폰 홈 화면에 앱처럼 추가**
   - 아이폰 **Safari**로 내 GitHub Pages 주소 접속
   - 하단 **공유 버튼 → 홈 화면에 추가**
