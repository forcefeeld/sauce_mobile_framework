# features/login.feature
# Shared across iOS and Android — platform determined at runtime via --platform flag

Feature: User login

  Background:
    Given the app is launched

  Scenario: Successful login with valid credentials
    When the user logs in with username "standard_user" and password "secret_sauce"
    Then the products page is displayed

  Scenario: Login fails with incorrect password
    When the user logs in with username "standard_user" and password "wrong_password"
    Then an error message is displayed
    And the error message contains "Username and password do not match"

  Scenario: Login fails with empty credentials
    When the user taps the login button without entering credentials
    Then an error message is displayed
    And the error message contains "Username is required"

  Scenario: Login fails with locked out user
    When the user logs in with username "locked_out_user" and password "secret_sauce"
    Then an error message is displayed
    And the error message contains "Sorry, this user has been locked out"
