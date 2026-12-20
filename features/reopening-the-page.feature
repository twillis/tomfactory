Feature: Reopening the page
  The page takes the token out of its address, so the address bar never shows it. Reloading the page, or opening its
  address again in the same browser, must still let the operator in; a browser that was never given the token must
  still be refused.

  Background:
    Given the workbench is started with the token "s3cret"

  Scenario: Reloading the page keeps it open
    Given the operator has opened the workbench with the token "s3cret"
    When the operator reloads the page
    Then the page lists the factory's runs, as it did before the reload

  Scenario: The address without the token opens the page again in the browser that was given it
    Given the operator has opened the workbench with the token "s3cret"
    When the operator opens the workbench's address, without a token, in a new tab of the same browser
    Then the page lists the factory's runs

  Scenario: A browser that was never given the token is still refused
    When a browser that has never opened the workbench asks for the run list without a token
    Then it is refused, and nothing about the factory's runs is in the reply

  Scenario: What the browser keeps is out of the page's scripts' reach and is accepted only from the workbench's own page
    When the operator opens the workbench with the token "s3cret"
    Then the page's own scripts cannot read what the browser keeps to let it back in
    And the workbench accepts it only from its own page or the operator's own reload, typed address or new tab, and refuses it from any other site or port

  Scenario: A workbench started again, with a new token, does not let the old one in
    Given the operator has opened the workbench with the token "s3cret"
    And the workbench has been started again with the token "n3w"
    When the operator reloads the page
    Then it is refused, and nothing about the factory's runs is in the reply

  Scenario: Two workbenches open in one browser each keep their own way in
    Given a second workbench is started with the token "0ther", listening on another port
    And the operator has opened both, each with its own token
    When the operator reloads each page
    Then each page lists its factory's runs
