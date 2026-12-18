Feature: Reading a run's changes
  The operator reviews what a factory run changed from one page in the browser, before deciding to merge it.
  The page reads the factory and the codebase; it never changes either.

  Background:
    Given a codebase whose factory run 7 changed "app/greet.py", added "app/farewell.py" and deleted "app/old.py"
    And the workbench is started for that factory with the token "s3cret"

  Scenario: The page lists the factory's runs, newest first
    Given the factory also has run 6, which ended accepted
    When the operator opens the workbench with the token "s3cret"
    Then the runs are listed newest first: run 7, then run 6
    And each run shows its number, its codebase, its state and its outcome

  Scenario: Choosing a run shows the files it changed as a folder tree
    When the operator chooses run 7
    Then the files are shown under the folder "app": "farewell.py" added, "greet.py" changed and "old.py" deleted
    And the files are those the run's branch changed since the commit the run started from

  Scenario: Choosing a file shows it before and after the run, side by side
    When the operator chooses run 7 and the file "app/greet.py"
    Then the page shows "app/greet.py" as it was at the commit the run started from
    And beside it "app/greet.py" as it is at the tip of the run's branch

  Scenario Outline: An added or deleted file has nothing on one side
    When the operator chooses run 7 and the file "<file>"
    Then the side <empty side> is empty

    Examples:
      | file            | empty side |
      | app/farewell.py | before     |
      | app/old.py      | after      |

  Scenario: A run whose branch is gone says so
    Given run 7's branch has been deleted from the codebase
    When the operator chooses run 7
    Then the page says run 7's branch "factory/7-greet" is not in the codebase
    And no files are shown

  Scenario Outline: Only the operator's own browser, with the token, is answered
    When the page is asked for <what> <how>
    Then it is refused, and nothing about the factory's runs is in the reply

    Examples:
      | what           | how                        |
      | the run list   | without a token            |
      | the run list   | with the token "guess"     |
      | run 7's files  | without a token            |

  Scenario: The workbench listens on this machine only
    When the workbench is started
    Then it listens on 127.0.0.1, never on every address

  Scenario: Reviewing changes nothing
    When the operator opens the workbench, chooses run 7 and every file it changed
    Then the codebase's branches, commits and working files are as they were
    And the factory's records are as they were
