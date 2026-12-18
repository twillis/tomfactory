Feature: Reading what the runs cost
  The operator wants to see what the factory's runs cost, the way the factory's earlier viewer showed it: for each
  codebase, every run with its cost by phase and the lines it changed, and whether runs are getting cheaper. The
  workbench reads the factory's own `costs` command, and changes nothing.

  Background:
    Given the factory's costs hold run 9 on "/work/app", a change, accepted, $6.00: design $2.00, tests and build $3.00, review and docs $1.00, with 300 lines of code, 100 of tests and 50 of docs changed, and 1 question the operator answered
    And they hold run 8 on "/work/app", a tidy-code run, rejected, $4.00, with no change size recorded
    And they hold run 7 on "/work/lib", a change, accepted, $2.00, with 40 lines of code changed
    And the workbench is started for that factory with the token "s3cret"

  Scenario: Each codebase's runs are shown together, newest first, with what each cost by phase
    When the operator chooses the costs
    Then "/work/app" shows run 9 then run 8, and "/work/lib" shows run 7
    And run 9 shows $6.00: design $2.00, tests and build $3.00, review and docs $1.00

  Scenario: A run shows the lines it changed and what each 100 lines of code cost
    When the operator chooses the costs
    Then run 9 shows 300 lines of code, 100 of tests and 50 of docs, at $2.00 per 100 lines of code
    And run 8 shows no change size and no cost per 100 lines

  Scenario: A run shows how many questions the operator answered
    When the operator chooses the costs
    Then run 9 shows 1 question the operator answered

  Scenario: Each codebase shows its median cost over its recent accepted runs, against the runs before them
    Given the factory's costs hold instead only 12 accepted runs on "/work/app", costing $1 to $12, newest the cheapest
    When the operator chooses the costs
    Then "/work/app" shows a median of $5.50 over its newest 10 accepted runs, against $11.50 over the 2 before them

  Scenario: Only the operator's own browser, with the token, is answered
    When the page is asked for the costs without a token
    Then it is refused, and nothing about the factory's runs is in the reply
