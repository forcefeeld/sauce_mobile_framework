# Sauce Labs My Demo App — Mobile Test Framework

Cross-platform iOS + Android test automation using Appium 2, pytest-bdd, and Claude AI failure triage.

## Project structure

```
sauce_mobile_framework/
├── config/
│   ├── ios.yaml              # XCUITest capabilities
│   └── android.yaml          # UIAutomator2 capabilities
├── features/
│   ├── login.feature         # Shared Gherkin — runs on both platforms
│   └── products.feature
├── pages/
│   ├── base_page.py          # Shared helpers (waits, tap, scroll)
│   ├── page_factory.py       # Returns platform-correct page object
│   ├── ios/
│   │   ├── login_page.py     # XCUITest locators
│   │   └── products_page.py
│   └── android/
│       ├── login_page.py     # UIAutomator2 locators
│       └── products_page.py
├── steps/
│   ├── login_steps.py        # Shared step definitions
│   └── products_steps.py
├── ai_triage/
│   └── triage_agent.py       # Claude failure analysis agent
├── conftest.py               # Driver lifecycle + AI triage hook
├── pytest.ini
├── requirements.txt
└── Makefile
```

## Prerequisites

- Python 3.11+
- Node.js 18+ (for Appium)
- Xcode + iOS Simulator (for iOS)
- Android Studio + AVD Manager (for Android)
- Appium 2.x server + drivers

## Setup

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Appium 2 and drivers
```bash
npm install -g appium
appium driver install xcuitest      # iOS
appium driver install uiautomator2  # Android
```

### 3. Download the Sauce Labs My Demo App
- iOS (.app): https://github.com/saucelabs/my-demo-app-ios/releases
- Android (.apk): https://github.com/saucelabs/my-demo-app-android/releases

### 4. Update config files
Edit `config/ios.yaml` and `config/android.yaml`:
- Set `app` to the absolute path of your downloaded .app / .apk
- Set `deviceName` to match your simulator/emulator name
- Set `platformVersion` to match your simulator OS version

### 5. Start Appium server
```bash
appium
```

### 6. Set your Anthropic API key (for AI triage)
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Running tests

```bash
# iOS
make ios

# Android
make android

# Login feature only
make ios-login
make android-login

# Smoke suite only
make ios-smoke

# Open HTML report
make report
```

## How AI triage works

On every test failure, the framework automatically:
1. Captures a screenshot
2. Sends the test name, scenario, platform, and traceback to Claude
3. Gets back a structured triage: `category`, `root_cause`, `confidence`, `recommended_action`, `fix_hint`, `should_rerun`
4. Prints a summary inline and appends to `triage_report.json`

Categories: `real_bug` · `flaky_test` · `environment_issue` · `test_code_defect` · `data_issue` · `appium_issue` · `unknown`

## Adding a new page

1. Create `pages/ios/my_page.py` with XCUITest locators extending `BasePage`
2. Create `pages/android/my_page.py` with UIAutomator2 locators extending `BasePage`
3. Register both in `pages/page_factory.py`
4. Write your feature file in `features/`
5. Write shared steps in `steps/`

## Adding a new feature file

Feature files in `features/` run on whichever platform you pass via `--platform`. No platform-specific feature files needed — the `PageFactory` handles the switch transparently.
