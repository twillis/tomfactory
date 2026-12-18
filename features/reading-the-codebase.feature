Feature: Reading the codebase beside the coordinator
  The operator reads a codebase the factory works on, file by file, in the same page as the runs and the
  conversation, and asks the coordinator about what is on screen. Reading changes nothing.

  Background:
    Given a codebase whose last commit holds "README.md", "app/greet.py" and "app/util/text.py"
    And the factory's runs include run 7 on that codebase
    And the workbench is started for that factory with the token "s3cret"

  Scenario: The codebases to read are those the factory's runs worked on
    Given the factory's runs also include run 6 on another codebase, and run 5 on the first one again
    When the operator opens the workbench with the token "s3cret"
    Then two codebases are offered to read, each once

  Scenario: Choosing a codebase shows its files as a folder tree
    When the operator chooses the codebase
    Then "README.md" is shown at the top, and "greet.py" under "app", and "text.py" under "app/util"
    And the files are those of the codebase's last commit

  Scenario: A file not yet committed is not shown
    Given the codebase has a file "draft.py" that has not been committed
    When the operator chooses the codebase
    Then "draft.py" is not among the files shown

  Scenario: Choosing a file shows its text as last committed
    Given "app/greet.py" has been changed since its last commit, and not committed
    When the operator chooses the codebase and the file "app/greet.py"
    Then the page shows "app/greet.py" as it is in the codebase's last commit

  Scenario: A file outside the codebase's last commit is not shown
    When the page is asked for the codebase's file "../secrets.txt"
    Then it is not found, and the reply holds nothing outside the codebase

  Scenario: Asking about the file on screen tells the coordinator what the operator is looking at
    Given the operator is reading lines 3 to 5 of "app/greet.py"
    When the operator sends "why is this here?"
    Then the coordinator is sent "why is this here?" with the codebase, "app/greet.py" and lines 3 to 5 named
    And the conversation shows "why is this here?" with "app/greet.py, lines 3 to 5" beside it

  Scenario: A message sent with nothing on screen names nothing
    When the operator sends "what's next?" with no file chosen
    Then the coordinator is sent "what's next?" alone

  Scenario: The runs, the codebase and the conversation share one page
    When the operator opens the workbench with the token "s3cret"
    Then the one page offers the runs, the codebases and the conversation together

  Scenario: Reading the codebase changes nothing
    When the operator chooses the codebase and every file in it
    Then the codebase's branches, commits and working files are as they were
