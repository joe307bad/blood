#!/bin/sh
# What Garden shows when an agent leaves a step out, for the report in .garden/plans/asq74-agent-memory-audit.md.
# Each scene works in an empty project of its own with the real `garden mcp`, and fails when Garden does something else
# than the report says: then the report is out of date. usage: skipped.sh NAME   (needs `garden` and git on PATH)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
# The project, the agents' sessions and the checks are those of check.sh, all of it before its own scenes.
eval "$(sed '/^case \$1 in/,$d' "$here/check.sh")"
gate() { garden ticket "${2:-go}" | grep "passed: $1" || true; }
stands() { has "$(gate "$1")" "  passed: $1"; }
said() { answer "$1" | grep -v "Nobody is signed in" | sed "s/ Pictures aren.t at the server yet.*//"; }
open_() { has "$(gate "$1")" "not passed: $1"; }
green() { ran PASS ""; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'end_run {}' 'save_ticket {"id":"go","pr":"https://example.org/pull/1"}' 'add_evidence {"ticket":"go","gate":"shots","link":"https://example.org/pull/1#c"}' >/dev/null; }

case "$1" in
  no-run) # Tests ran, and nobody handed them in.
    shop; ran PASS ""; out=$(agent 'start_run {"app":"shop","ticket":"go"}' 'end_run {}'); has "$out" "has ended"
    hasnt "$(answer "$out")" "handed"; has "$(garden show shop/buy/pay)" "never ran"; open_ "Scenario passed"
    told "end_run, with nothing handed in" "$(said "$out")"; told "What people see" "$(gate "Scenario passed")" ;;
  no-turn) # Results are handed in without a turn: they count for whatever is checked out where the agent is.
    shop; git checkout -q -b go; git commit -q --allow-empty -m "the work"; work_=$(git rev-parse --short=7 HEAD)
    ran PASS ""; git checkout -q main; main_=$(git rev-parse --short=7 HEAD)
    out=$(agent 'add_evidence {"app":"shop","output":"output.xml"}'); has "$out" "Recorded 1 tests of Shop at $main_"; hasnt "$(answer "$out")" "turn"
    hasnt "$(garden show shop/buy/pay)" "$work_"; told "It ran on the branch at $work_, and main is checked out" "$(said "$out")" ;;
  hand-written) # What is handed in is believed: nothing ran here, the file was written by hand.
    shop; ran PASS ""; out=$(agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}'); has "$out" "1 passed, 0 failed"
    stands "Scenario passed"; told "An output.xml that no run wrote" "$(said "$out")"; told "What people see" "$(gate "Scenario passed")" ;;
  uncommitted) # Files were changed and not committed: the agent is warned, and the results count for the commit all the same.
    shop; echo "# more" >> tests/shop.robot; ran PASS ""; out=$(agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}')
    warned=$(echo "$out" | grep -o "CAREFUL[^\\]*"); has "$warned" "1 file has changes"; stands "Scenario passed"; hasnt "$(garden ticket go)" "changes"
    told "What the agent is told" "$warned"; told "What people see" "$(gate "Scenario passed")" ;;
  no-check) # A newer commit, and nobody asked for the gates again.
    shop; git checkout -q -b go; agent 'save_ticket {"id":"go","branch":"go"}' >/dev/null; green; agent 'check_gates {"ticket":"go"}' >/dev/null; has "$(garden tickets)" "go): 4 of 4"
    git commit -q --allow-empty -m "newer"; new=$(git rev-parse --short=7 HEAD); has "$(garden tickets)" "go): 4 of 4"; hasnt "$(garden ticket go || true)" "$new"
    told "A newer commit, $new, and nobody called check_gates" "$(garden tickets | grep go)"
    # Without an address on GitHub, the branch in the checkout says which commit is the newest.
    agent 'save_ticket {"id":"go","pr":""}' 'check_gates {"ticket":"go"}' >/dev/null; open_ "Scenario passed"; told "After check_gates" "$(gate "Scenario passed")" ;;
  any-link) # The screenshots' address is taken as it is.
    shop; ran PASS ""; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'save_ticket {"id":"go","pr":"https://example.org/pull/1"}' >/dev/null; open_ "Screenshots in the PR"
    agent 'add_evidence {"ticket":"go","gate":"shots","link":"https://example.com/nothing-here"}' >/dev/null; stands "Screenshots in the PR"; has "$(garden tickets)" "go): 4 of 4"
    told "An address of a page that isn't there" "$(gate "Screenshots in the PR")" ;;
  old-pictures) # The tests pass again at a newer commit, and the comment shows the pictures of the one before.
    shop; green; git commit -q --allow-empty -m "newer"; new=$(git rev-parse --short=7 HEAD); agent 'check_gates {"ticket":"go"}' >/dev/null
    printf 'another' > shot.png; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'check_gates {"ticket":"go"}' >/dev/null
    has "$(gate "Scenario passed")" "$new"; stands "Screenshots in the PR"; told "New pictures at $new, and the old comment" "$(garden ticket go | grep "passed: S")" ;;
  any-number) # A number is taken as it is, and stays when there is a newer commit.
    shop; agent 'save_ticket {"id":"go","gates":[{"id":"launch","name":"Launch","needs":"number","unit":"ms","under":300}]}' 'add_evidence {"ticket":"go","gate":"launch","number":1}' >/dev/null; stands "Launch"; old=$(git rev-parse --short=7 HEAD)
    git commit -q --allow-empty -m "newer"; agent 'check_gates {"ticket":"go"}' >/dev/null; stands "Launch"; has "$(gate Launch)" "at $old"; told "A number nobody measured, and a newer commit since" "$(gate Launch)" ;;
  untested-criterion) # A criterion without a test doesn't keep the usual gates closed.
    shop; agent 'save_ticket {"id":"go","criteria":["People can pay","People get their money back"]}' >/dev/null; green; agent 'check_gates {"ticket":"go"}' >/dev/null; out=$(garden ticket go || true)
    has "$(garden tickets)" "go): 4 of 4"; has "$out" "AC-2: People get their money back"; told "No test proves AC-2" "$(garden tickets | grep go)
$(echo "$out" | sed -n '/acceptance criteria/,$p' | head -5)" ;;
  deleted-test) # A test that fails is taken out, and the rest passes.
    printf 'It pays back\n    [Tags]    case:shop/buy/pay\n    Fail    not yet\n' >> tests/shop.robot; git commit -qam "both"; shop; ran PASS ""
    agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'check_gates {"ticket":"go"}' >/dev/null; open_ "Scenario passed"; told "With a test that never passed" "$(gate "Scenario passed")"
    git checkout -q HEAD~1 -- tests/shop.robot; git commit -qm "without it"; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'check_gates {"ticket":"go"}' >/dev/null
    stands "Scenario passed"; hasnt "$(garden ticket go || true)" "pays back"; told "After that test was deleted" "$(gate "Scenario passed")" ;;
  no-start-work) # An agent takes a turn for a ticket, and doesn't say that it works on it.
    shop; session 3; ask 3 'start_run {"app":"shop","ticket":"go","agent":"Claude"}' >/dev/null; hasnt "$(garden tickets)" "in progress"; has "$(garden status)" "for go by Claude"
    told "Track's line of the ticket" "$(garden tickets | grep go)"; told "The queue knows it" "$(garden status | grep "by Claude" | sed 's/, since.*//')" ;;
  no-end-work) # The step is done, and the agent doesn't say so.
    shop; session 3; ask 3 'start_work {"ticket":"go","gate":"passed","agent":"Claude"}' >/dev/null; ran PASS ""
    for c in 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'end_run {}'; do ask 3 "$c" >/dev/null; done
    has "$(gate "Scenario passed")" "  passed: "; has "$(gate "Scenario passed")" "in progress by Claude"; told "The step is done" "$(gate "Scenario passed")"
    exec 3>&-; n=0; while garden tickets | grep -q "in progress"; do n=$((n+1)); [ $n -lt 50 ] || fail "it stays in progress after its session"; sleep 0.2; done ;;
  two-agents) # Two agents begin on the same ticket, and neither hears of the other.
    shop; session 3; session 4; a=$(ask 3 'start_work {"ticket":"go","gate":"passed","agent":"Claude"}'); b=$(ask 4 'start_work {"ticket":"go","gate":"passed","agent":"Helper"}')
    hasnt "$b" "Claude"; has "$(garden tickets)" "in progress by Claude and Helper"; told "What the second one is told" "$b"; told "What people see" "$(garden tickets | grep go)" ;;
  two-apps) # Two applications are tested at once on one machine.
    shop; agent 'save_app {"id":"blog","name":"Blog","tests":{"folder":"tests"}}' >/dev/null; session 3; session 4
    has "$(ask 3 'start_run {"app":"shop","agent":"Claude"}')" "It is your turn"; has "$(ask 4 'start_run {"app":"blog","agent":"Helper"}')" "It is your turn"
    told "Both have their turn" "$(garden status | grep "running: " | sed 's/, since.*//')" ;;
  no-end-run) # An agent keeps its turn and does something else. The next waits ten minutes, and no longer.
    shop; session 3; session 4; ask 3 'start_run {"app":"shop","agent":"Claude"}' >/dev/null; has "$(ask 4 'start_run {"app":"shop","agent":"Helper"}')" "Not your turn"
    back Claude heard 590; has "$(ask 4 'start_run {"app":"shop","agent":"Helper"}')" "Not your turn"; back Claude heard 610; has "$(ask 4 'start_run {"app":"shop","agent":"Helper"}')" "It is your turn"
    out=$(ask 3 'end_run {}'); has "$out" "was passed on"; told "After ten minutes the other has it, and the first is told" "$out" ;;
  no-merge-mark) # No tool marks a ticket as merged, and one that is stays in the list.
    shop; git checkout -q -b go; git commit -q --allow-empty -m work; agent 'save_ticket {"id":"go","branch":"go"}' >/dev/null; green; git checkout -q main; git merge -q --no-ff -m merged go
    agent 'check_gates {"ticket":"go"}' >/dev/null; hasnt "$(garden tickets)" "merged"
    tools=$({ hello; echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'; } | garden mcp | python3 -c 'import json, sys; print(" ".join(t["name"] for l in sys.stdin for t in json.loads(l).get("result", {}).get("tools", [])))'); has "$tools" "check_gates"; hasnt "$tools" "merge"
    told "Its work is in main" "$(garden tickets | grep go)" ;;
  plan-file) # A plan is written as a file while no Garden runs. The next call finds it.
    shop; mkdir -p .garden/plans; printf '# How\n\nFirst this.\n' > .garden/plans/go.md; hasnt "$(garden ticket go || true)" "First this"; told "Before any agent calls Garden" "$(garden ticket go | grep -c "First this" || true) lines of the plan"
    has "$(agent 'show_ticket {"ticket":"go"}')" "First this"; has "$(garden ticket go || true)" "First this"; told "After show_ticket" "$(garden ticket go | grep "First this")" ;;
  listener-left-out) # Robot runs in a turn, without Garden's listener: nobody sees it run, and there is no video.
    shop; session 3; ask 3 'start_run {"app":"shop","agent":"Claude"}' >/dev/null; robot --outputdir out tests >/dev/null; hasnt "$(garden status)" "at test"
    out=$(ask 3 'add_evidence {"app":"shop","output":"out/output.xml"}'); has "$out" "1 passed"; has "$out" "0 videos"; told "What is recorded" "$(echo "$out" | head -1)" ;;
  turn-gone) # Robot runs with Garden's listener after the turn has ended: no test runs.
    shop; session 3; out=$(ask 3 'start_run {"app":"shop","agent":"Claude"}'); ask 3 'end_run {}' >/dev/null
    echo "$out" | grep "robot --listener" > run.sh; sh run.sh > ran.txt 2>&1 || true; has "$(cat ran.txt)" "call start_run again"; told "robot, after end_run" "$(grep -o "This run's turn.*" ran.txt | head -1)" ;;
  criteria-gone) # A criterion is taken out after everything passed, and nobody is told.
    shop; agent 'save_ticket {"id":"go","criteria":["People can pay","People get their money back"]}' >/dev/null; green; agent 'check_gates {"ticket":"go"}' >/dev/null; has "$(garden tickets)" "go): 4 of 4"
    out=$(agent 'save_ticket {"id":"go","criteria":["People can pay"]}'); hasnt "$out" "money back"; has "$(garden tickets)" "go): 4 of 4"; hasnt "$(garden ticket go || true)" "money back"
    told "AC-2 was taken out" "$(gate "AC written")" ;;
  wrong-pr) # Any address is taken for the pull request. When it can't be read, what was known before counts.
    shop; green; out=$(agent 'check_gates {"ticket":"go"}'); has "$(garden tickets)" "go): 4 of 4"; has "$out" "GitHub didn't say"; hasnt "$(garden ticket go || true)" "GitHub didn't say"
    told "A pull request that isn't there: only the agent is told" "$(echo "$out" | grep -o "GitHub didn.t say[^\"]*")"; told "What people see" "$(garden tickets | grep go)" ;;
  *) fail "no scene $1" ;;
esac
echo "$1: ok"
