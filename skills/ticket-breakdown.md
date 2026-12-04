# Ticket breakdown

When and how the Planner splits a ticket into sub-tickets.

## Split test

Keep one ticket and one pull request unless every piece passes all three:

1. It can be merged and verified on its own.
2. It touches separate code from the other pieces, so parallel pull requests do not conflict.
3. It delivers a slice of user-visible behaviour end to end. Layers (backend, frontend, schema) are units inside one pull request, never separate tickets.

A large pull request is a reason to order the commits and write a review guide, not a reason to split.

## Creating sub-tickets

Create each sub-ticket in the same project with no assignee, so the workflow hands it to triage. It carries its own five ticket fields, with the acceptance criteria it covers copied from the spec. Start its description with `路線：bug` or `路線：feature` so triage is immediate.

- Independent pieces: create them all with status `todo`.
- Ordered pieces: give them `--stage 1`, `--stage 2`, ... and status `todo`; a later stage starts when the earlier one closes.

Post one comment on the parent listing each sub-ticket, the acceptance criteria it covers, and why it is independent. The breakdown is done when every acceptance criterion in the spec belongs to exactly one sub-ticket.
