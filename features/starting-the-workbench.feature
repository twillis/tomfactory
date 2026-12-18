Feature: Starting the workbench
  The operator starts the workbench with one command, installed once, and it can open its page in the browser.

  Scenario: The workbench is a command of its own
    When the workbench is installed
    Then it gives the command "tomfactory-workbench", which starts it as "python -m workbench" does

  Scenario: Asked to, the workbench opens its page in the browser
    When the workbench is started with "--open"
    Then the browser is asked to open the page's address, with its token, once the workbench is listening

  Scenario: Not asked to, it opens nothing
    When the workbench is started without "--open"
    Then the browser is not asked to open anything
    And the page's address, with its token, is printed as before
