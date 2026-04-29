# features/login.feature
# Example feature file — AI triage will analyze failures from these scenarios

Feature: User login

  Scenario: Successful login with valid credentials
    Given the login page is displayed
    When the user enters valid credentials
    Then the user is redirected to the dashboard

  Scenario: Login fails with invalid password
    Given the login page is displayed
    When the user enters an invalid password
    Then an error message is displayed

  Scenario: Login page loads within acceptable time
    Given the app is running
    When the login page is requested
    Then the page loads in under 2 seconds
