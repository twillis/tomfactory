Feature: Arranging the page
  The page has three panes: the runs and files on the left, what the operator chose in the centre, and the
  conversation with the coordinator on the right. The operator gives the room to the pane in use. Each side pane is
  normal, maximised or collapsed; the centre, the main content, is normal or maximised and never collapses, since
  maximising a side pane already hides it. Panes are arranged by choosing, never by dragging. (The operator,
  2026-12-20.)

  Background:
    Given the workbench is started for a factory with the token "s3cret"
    And the operator opens it in a browser

  Scenario: The page opens with its three panes at their normal size
    Then the left, centre and right panes are shown at their normal size

  Scenario Outline: Maximising a pane gives it the page, with a way back to each of the others
    When the operator maximises the <pane> pane
    Then the <pane> pane fills the page but for a rail for each of the other two panes
    When the operator chooses one of those rails
    Then the three panes are shown at their normal size

    Examples:
      | pane   |
      | left   |
      | centre |
      | right  |

  Scenario Outline: Collapsing a side pane leaves a rail, named for it, that brings it back
    When the operator collapses the <pane> pane
    Then the <pane> pane is shown only as a rail named "<name>", and the centre pane takes its room
    When the operator chooses the rail named "<name>"
    Then the three panes are shown at their normal size

    Examples:
      | pane  | name        |
      | left  | Runs        |
      | right | Coordinator |

  Scenario: The centre pane cannot be collapsed
    Then the centre pane can be maximised, and offers no way to collapse it

  Scenario: The page keeps its arrangement when it is opened again
    Given the operator has collapsed the left pane
    When the operator opens the workbench again in the same browser
    Then the left pane is shown only as a rail named "Runs"
