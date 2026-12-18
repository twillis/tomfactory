Feature: Reading a run's steps in detail
  The story says how a run went; the operator also wants to see why. Beside the story, the workbench shows the run's
  facts and the stages it went through, every check on every step, and, for any step chosen, what its agent was
  asked and what it produced. It reads the factory's own record of the run, and changes nothing.

  Background:
    Given the factory's run 7 was asked "Add a farewell page."
    And its target is "/work/app", its branch "factory/7-farewell", its kind "change" and its attempt limit 3
    And its stages were planning by the planner, done in 2 tries, and building by the code writer, done in 1
    And its step 70, "build" by the code writer, was asked "# Task: build it" and produced the summary "Built /bye."
    And step 70's checks were "tests_pass", which passed, and "lines_within_length", which failed with "2 lines"
    And its step 71, "test", run by the factory itself, produced the output "3 passed"
    And the workbench is started for that factory with the token "s3cret"

  Scenario: The story shows the run's facts
    When the operator chooses run 7's story
    Then it shows run 7's target "/work/app", branch "factory/7-farewell", kind "change" and attempt limit 3
    And it shows when run 7 started and when it ended

  Scenario: The story shows each stage of the run, who did it, how it stands and how many tries it took
    When the operator chooses run 7's story
    Then the stages are shown in order: planning by the planner, done in 2 tries; building by the code writer, done in 1

  Scenario: Every check on a step is shown, whether it passed, and what it said when it failed
    When the operator chooses run 7's story
    Then step 70 shows "tests_pass" passed
    And step 70 shows "lines_within_length" failed, with "2 lines"

  Scenario: Choosing a step shows what its agent was asked and what it produced
    When the operator chooses step 70 of run 7
    Then it shows step 70 was "build" by the code writer, asked "# Task: build it"
    And it shows step 70 produced the summary "Built /bye."
    And it shows step 70's checks as the story does

  Scenario: A step the factory ran itself shows its output, and was asked nothing
    When the operator chooses step 71 of run 7
    Then it shows step 71 was asked nothing
    And it shows step 71 produced the output "3 passed"

  Scenario: A step the run does not hold is not found
    When the page is asked for step 99 of run 7
    Then it is not found, and nothing about any step is in the reply

  Scenario: Only the operator's own browser, with the token, is answered
    When the page is asked for step 70 of run 7 without a token
    Then it is refused, and nothing about the factory's runs is in the reply
