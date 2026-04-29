# Makefile — common commands for the Sauce Mobile Framework

.PHONY: ios android ios-smoke android-smoke install clean report

install:
	pip install -r requirements.txt

# Run full suite on iOS
ios:
	pytest --platform=ios

# Run full suite on Android
android:
	pytest --platform=android

# Smoke tests only
ios-smoke:
	pytest --platform=ios -m smoke

android-smoke:
	pytest --platform=android -m smoke

# Login feature only
ios-login:
	pytest --platform=ios features/login.feature

android-login:
	pytest --platform=android features/login.feature

# Run both platforms in parallel (requires pytest-xdist + 2 Appium servers)
parallel:
	pytest --platform=ios & pytest --platform=android

# Open HTML report
report:
	open reports/report.html

clean:
	rm -rf reports/ screenshots/ triage_report.json .pytest_cache __pycache__
