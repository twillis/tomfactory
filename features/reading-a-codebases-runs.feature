Feature: Reading a codebase's runs
  The run list shows only the newest runs, so it stays readable. To reach an older run, the operator opens a
  codebase's own page, which lists every run the factory holds on that codebase. The workbench reads the factory's
  own commands, and changes nothing.

  Background:
    Given the factory holds 12 runs on "/work/app", runs 1 to 12, and run 13 on "/work/lib"
    And the workbench is started for that factory with the token "s3cret"

  Scenario: The run list still shows only the newest runs
    When the operator opens the page
    Then the run list shows the newest 10 runs, run 13 first

  Scenario: A codebase's page lists every run on it, newest first
    When the operator chooses the runs of "/work/app"
    Then it lists all 12 of its runs, run 12 first and run 1 last
    And each shows its number, the start of what it was asked, how it ended or how it stands, and the day it began
    And run 13, on "/work/lib", is not among them

  Scenario: An older run opens like any other
    When the operator chooses run 1 from the runs of "/work/app"
    Then its story is shown, and the files it changed

  Scenario: A codebase the factory has no run on is not found
    When the operator asks for the runs of "/work/nothing"
    Then it is not found, and the reply says no run of the factory's is on that codebase

  Scenario: Only the operator's own browser, with the token, is answered
    When the page is asked for the runs of "/work/app" without a token
    Then it is refused, and nothing about the factory's runs is in the reply
