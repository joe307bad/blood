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

# Runs what start_run said, which is Robot with Garden's listener: run ANSWER
run() { echo "$1" | grep "robot --listener" > run.sh; sh run.sh > ran.txt 2>&1 || true; }
# Waits until `garden status` says something: until_status WORDS
until_status() { n=0; until garden status | grep -q "$1"; do n=$((n+1)); [ $n -lt 300 ] || fail "status never says \"$1\": $(garden status; cat ran.txt 2>/dev/null)"; sleep 0.1; done; }
# A test that takes long enough to be seen.
slow() { printf '*** Test Cases ***\nIt pays\n    [Tags]    case:shop/buy/pay    AC-1\n    Sleep    %s\n' "$1" > tests/shop.robot; git commit -qam slow; }

case "$1" in
  no-run) # Tests ran in a turn, and nobody handed them in.
    shop; session 3; out=$(ask 3 'start_run {"app":"shop","ticket":"go"}'); run "$out"; has "$(cat ran.txt)" "1 test, 1 passed"
    out=$(ask 3 'end_run {}'); has "$out" "has ended"; hasnt "$out" "handed"; has "$(garden show shop/buy/pay)" "never ran"; open_ "Scenario passed"
    told "end_run, after a test passed that nobody handed in" "$(echo "$out" | head -1)"; told "What people see" "$(gate "Scenario passed")" ;;
  no-turn) # Results are handed in without a turn: they count for the version that ran, whatever is checked out now.
    shop; git checkout -q -b go; git commit -q --allow-empty -m "the work"; work_=$(git rev-parse --short=7 HEAD)
    ran PASS ""; git checkout -q main; main_=$(git rev-parse --short=7 HEAD)
    out=$(agent 'add_evidence {"app":"shop","output":"output.xml"}'); has "$out" "Recorded 1 tests of Shop at $work_"; has "$(garden show shop/buy/pay)" "$work_"
    agent 'save_ticket {"id":"go","branch":"main"}' 'check_gates {"ticket":"go"}' >/dev/null; open_ "Scenario passed"; told "It ran on the branch at $work_, and main is checked out at $main_" "$(said "$out")"; told "What people see" "$(gate "Scenario passed")"
    rm garden.json; out=$(agent 'add_evidence {"app":"shop","output":"output.xml"}'); has "$out" "Call start_run"; hasnt "$out" "Recorded 1"; told "Without the listener's note" "$(said "$out")" ;;
  hand-written) # Nothing ran here, the file was written by hand: it is kept, and turns nothing green.
    shop; ran PASS ""; rm garden.json; out=$(agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}'); has "$out" "1 passed, 0 failed"; has "$out" "TURN NO GATE GREEN"
    open_ "Scenario passed"; has "$(gate "Scenario passed")" "Garden didn't see it run"; has "$(garden show shop/buy/pay)" "Garden didn't see it run"; told "An output.xml that no run wrote" "$(said "$out")"; told "What people see" "$(gate "Scenario passed")"
    # The note of an earlier run, left in the folder, isn't about this one.
    seen; sed 's/0\.020/7.300/' output.xml > other.xml; agent 'add_evidence {"app":"shop","output":"other.xml"}' >/dev/null; open_ "Scenario passed"
    agent 'add_evidence {"app":"shop","output":"output.xml"}' >/dev/null; stands "Scenario passed"
    # And a run that doesn't count takes nothing away from one that does.
    ran FAIL "half done"; rm garden.json; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'end_run {}' 'check_gates {"ticket":"go"}' >/dev/null; stands "Scenario passed" ;;
  uncommitted) # Files were changed and not committed: the results are kept, and don't count for the commit.
    shop; session 3; echo "# more" >> tests/shop.robot; out=$(ask 3 'start_run {"app":"shop","ticket":"go"}'); warned=$(echo "$out" | grep "CAREFUL"); has "$warned" "1 file has changes"; told "What the agent is told at the start" "$warned"
    hand() { folder=$(grep -o "^Output: .*" ran.txt | sed 's/^Output: *//'); ask 3 "add_evidence {\"app\":\"shop\",\"output\":\"$folder\"}"; }
    run "$out"; said_=$(hand); has "$said_" "1 file wasn't as committed: tests/shop.robot"; open_ "Scenario passed"; has "$(gate "Scenario passed")" "tests/shop.robot"
    told "What the agent is told at the end" "$(echo "$said_" | head -1)"; told "What people see" "$(gate "Scenario passed")"
    # Put back: the same turn, and now it counts. A plan that changes meanwhile is Garden's own doing.
    git checkout -q tests/shop.robot; mkdir -p .garden/plans; echo "# How" > .garden/plans/go.md; git add .garden; git commit -qm plan; echo more >> .garden/plans/go.md
    run "$out"; has "$(hand)" "it ran at $(git rev-parse --short=7 HEAD)"; open_ "Scenario passed"
    ask 3 'end_run {}' >/dev/null; out=$(ask 3 'start_run {"app":"shop","ticket":"go"}'); run "$out"; hasnt "$(hand)" "NO GATE"; stands "Scenario passed"
    # A new test that nobody added to git, in a file whose name isn't English.
    printf '*** Test Cases ***\nEs zahlt\n    Log    ja\n' > "$(printf 'tests/gr\303\266\303\237e.robot')"; out=$(ask 3 'start_run {"app":"shop"}'); run "$out"; has "$(hand)" "$(printf 'tests/gr\303\266\303\237e.robot')"
    # What a test needs beside it counts as well.
    rm tests/gr*.robot; echo "VALUE = 1" > new-helper.py; run "$out"; has "$(hand)" "new-helper.py" ;;
  parts) # A run in two parts, one of them from before a change was taken back: only that one doesn't count.
    printf 'It pays back\n    [Tags]    case:shop/buy/pay\n    Log    back\n' >> tests/shop.robot; git commit -qam both; shop; agent 'start_run {"app":"shop","ticket":"go"}' > start.txt
    listener=$(grep -o "listener '[^']*'" start.txt | head -1 | sed "s/listener '//;s/'$//"); [ -n "$listener" ] || listener=$(grep -o 'listener [^ ]*' start.txt | head -1 | sed 's/listener //'); [ -n "$listener" ] || fail "no listener: $(cat start.txt)"
    robot --listener "$listener" --outputdir run/one --test "It pays" tests >/dev/null; echo "# more" >> tests/shop.robot; robot --listener "$listener" --outputdir run/two --test "It pays back" tests >/dev/null; git checkout -q tests/shop.robot
    out=$(agent 'add_evidence {"app":"shop","output":"run"}' 'end_run {}'); has "$out" "1 file wasn't as committed"; g=$(gate "Scenario passed"); has "$g" "“It pays back” passed, but doesn't count"; hasnt "$g" "“It pays” passed"; told "Two parts, one of them with a changed file" "$g" ;;
  before-update) # A result from a Garden that didn't look at any of this has no doubt in it, and stays as it was. It turns red only by a newer run.
    shop; ran PASS ""; rm garden.json; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'end_run {}' >/dev/null; open_ "Scenario passed"
    python3 -c 'import re, sqlite3, sys; d = sqlite3.connect(sys.argv[1]); [d.execute("update %s set %s = ? where id = ?" % (t, c), (re.sub(r",\"doubt\":\"[^\"]*\"", "", x), i)) for t, c in (("tests", "test"), ("recordings", "recording")) for i, x in d.execute("select id, %s from %s" % (c, t)).fetchall()]; d.commit()' "$GARDEN_DB"
    agent 'save_ticket {"id":"go","pr":"https://example.org/pull/1"}' 'add_evidence {"ticket":"go","gate":"shots","link":"https://example.org/pull/1#c"}' 'check_gates {"ticket":"go"}' >/dev/null; stands "Scenario passed"; has "$(garden tickets)" "go): 4 of 4"; told "A green ticket from before the update, checked again" "$(garden ticket go | grep "passed: ")" ;;
  cloud) # A cloud agent's machine ran the tests in a checkout of its own, and the results are handed in from here.
    shop; agent 'start_run {"app":"shop","ticket":"go"}' > start.txt; listener=$(grep -o "listener '[^']*'" start.txt | head -1 | sed "s/listener '//;s/'$//"); [ -n "$listener" ] || fail "no listener: $(cat start.txt)"
    git clone -q . "$work/cloud"; ( cd "$work/cloud"; robot --listener "$listener" --outputdir "$work/brought" tests >/dev/null ); rm -rf "$work/cloud"
    git commit -q --allow-empty -m "newer here"; git checkout -q HEAD~1 2>/dev/null; out=$(agent "add_evidence {\"app\":\"shop\",\"ticket\":\"go\",\"output\":\"$work/brought\"}"); has "$out" "1 passed, 0 failed"; hasnt "$out" "NO GATE"
    has "$(garden show shop/buy/pay)" "passed at $(git rev-parse --short=7 HEAD)"; agent 'save_ticket {"id":"go","branch":""}' 'check_gates {"ticket":"go"}' >/dev/null; stands "Scenario passed"; told "Results from another machine" "$(gate "Scenario passed")" ;;
  no-check) # A newer commit of a ticket whose pull request isn't on GitHub, and nobody asked for the gates again.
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
    printf 'another' > shot.png; seen; agent 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'check_gates {"ticket":"go"}' >/dev/null
    has "$(gate "Scenario passed")" "$new"; stands "Screenshots in the PR"; told "New pictures at $new, and the old comment" "$(garden ticket go | grep "passed: S")" ;;
  any-number) # A number is taken as it is, and stays when there is a newer commit.
    shop; agent 'save_ticket {"id":"go","gates":[{"id":"launch","name":"Launch","needs":"number","unit":"ms","under":300}]}' 'add_evidence {"ticket":"go","gate":"launch","number":1}' >/dev/null; stands "Launch"; old=$(git rev-parse --short=7 HEAD)
    git commit -q --allow-empty -m "newer"; agent 'check_gates {"ticket":"go"}' >/dev/null; stands "Launch"; has "$(gate Launch)" "at $old"; told "A number nobody measured, and a newer commit since" "$(gate Launch)" ;;
  untested-criterion) # A new ticket's criterion without a test keeps Scenario passed closed, and the gate names it.
    shop; agent 'save_ticket {"id":"go","criteria":["People can pay","People get their money back"]}' >/dev/null; green; agent 'check_gates {"ticket":"go"}' >/dev/null; out=$(garden ticket go || true)
    has "$(garden tickets)" "go): 3 of 4"; open_ "Scenario passed"; has "$(gate "Scenario passed")" "no test of its use cases is tagged AC-2"; has "$out" "AC-2: People get their money back"; told "No test proves AC-2" "$(gate "Scenario passed")
$(echo "$out" | sed -n '/acceptance criteria/,$p' | head -5)" ;;
  deleted-test) # A test that fails is taken out, and the rest passes. The gate turns green, and the ticket says which test is gone.
    printf 'It pays back\n    [Tags]    case:shop/buy/pay    AC-1\n    Fail    not yet\n' >> tests/shop.robot; git commit -qam "both"; shop; session 3
    out=$(ask 3 'start_run {"app":"shop","ticket":"go"}'); run "$out"; folder=$(grep -o "^Output: .*" ran.txt | sed 's/^Output: *//'); for c in "add_evidence {\"app\":\"shop\",\"output\":\"$folder\"}" 'end_run {}' 'check_gates {"ticket":"go"}'; do ask 3 "$c" >/dev/null; done
    has "$(gate "Scenario passed")" "“It pays back” failed: not yet"; told "With a test that failed" "$(gate "Scenario passed")"
    git checkout -q HEAD~1 -- tests/shop.robot; git commit -qm "without it"; out=$(ask 3 'start_run {"app":"shop","ticket":"go"}'); run "$out"; folder=$(grep -o "^Output: .*" ran.txt | sed 's/^Output: *//')
    for c in "add_evidence {\"app\":\"shop\",\"output\":\"$folder\"}" 'end_run {}' 'check_gates {"ticket":"go"}'; do ask 3 "$c" >/dev/null; done
    stands "Scenario passed"; has "$(garden ticket go || true)" "“It pays back” is gone since"; told "After that test was deleted" "$(gate "Scenario passed")
$(garden ticket go | grep "is gone since")" ;;
  no-start-work) # An agent works on a ticket and doesn't say so. Nobody sees it until a test that the ticket needs runs.
    slow 4s; shop; session 3; ask 3 'show_ticket {"ticket":"go"}' >/dev/null; ask 3 'save_ticket {"id":"go","criteria":["People can pay","They get a receipt"]}' >/dev/null
    hasnt "$(garden tickets)" "in progress"; told "While it writes the criteria" "$(garden tickets | grep go)"
    out=$(ask 3 'start_run {"app":"shop","agent":"Claude"}'); run "$out" & until_status "at test 1 of 1, It pays"
    has "$(garden tickets)" "Scenario passed in progress by Claude"; told "While the test that it needs runs" "$(garden tickets | grep go)"; wait $! ;;
  no-end-work) # The step is done, and the agent doesn't say so.
    shop; session 3; ask 3 'start_work {"ticket":"go","gate":"passed","agent":"Claude"}' >/dev/null; ran PASS ""
    for c in 'start_run {"app":"shop","ticket":"go"}' 'add_evidence {"app":"shop","output":"output.xml"}' 'end_run {}'; do ask 3 "$c" >/dev/null; done
    has "$(gate "Scenario passed")" "  passed: "; has "$(gate "Scenario passed")" "in progress by Claude"; told "The step is done" "$(gate "Scenario passed")"
    exec 3>&-; n=0; while garden tickets | grep -q "in progress"; do n=$((n+1)); [ $n -lt 50 ] || fail "it stays in progress after its session"; sleep 0.2; done ;;
  two-agents) # Two agents begin on the same step. start_work doesn't say that somebody is there, and show_ticket does.
    shop; session 3; session 4; ask 3 'start_work {"ticket":"go","gate":"passed","agent":"Claude"}' >/dev/null; seen=$(ask 4 'show_ticket {"ticket":"go"}' | grep "Scenario passed"); has "$seen" "in progress by Claude"
    b=$(ask 4 'start_work {"ticket":"go","gate":"passed","agent":"Helper"}'); hasnt "$b" "Claude"; has "$(garden tickets)" "in progress by Claude and Helper"
    told "What start_work tells the second one" "$(echo "$b" | head -1)"; told "What show_ticket had told" "$seen"; told "What people see" "$(garden tickets | grep go)" ;;
  two-apps) # Two applications are tested at once on one machine.
    shop; agent 'save_app {"id":"blog","name":"Blog","tests":{"folder":"tests"}}' >/dev/null; session 3; session 4
    has "$(ask 3 'start_run {"app":"shop","agent":"Claude"}')" "It is your turn"; has "$(ask 4 'start_run {"app":"blog","agent":"Helper"}')" "It is your turn"
    told "Both have their turn" "$(garden status | grep "running: " | sed 's/, since.*//')" ;;
  no-end-run) # An agent keeps its turn and does something else. The next waits ten minutes, and no longer.
    shop; session 3; session 4; ask 3 'start_run {"app":"shop","agent":"Claude"}' >/dev/null; has "$(ask 4 'start_run {"app":"shop","agent":"Helper"}')" "Not your turn"
    back Claude heard 540; has "$(ask 4 'start_run {"app":"shop","agent":"Helper"}')" "Not your turn"; back Claude heard 610; has "$(ask 4 'start_run {"app":"shop","agent":"Helper"}')" "It is your turn"
    out=$(ask 3 'end_run {}'); has "$out" "was passed on"; told "After ten minutes the other has it, and the first is told" "$out" ;;
  no-merge-mark) # No tool marks a ticket as merged, and one that is stays in the list, if GitHub doesn't know its pull request.
    shop; git checkout -q -b go; git commit -q --allow-empty -m work; agent 'save_ticket {"id":"go","branch":"go"}' >/dev/null; green; git checkout -q main; git merge -q --no-ff -m merged go
    hasnt "$(answer "$(agent 'check_gates {"ticket":"go"}')")" "merged: marked"; out=$(answer "$(agent 'tickets {}')"); has "$out" "go): 4 of 4"; hasnt "$out" "merged"
    # Only the app calls it. When an agent's tool does too, this fails.
    [ -z "$(grep -rl "mark_merged" "$root/garden/cli")" ] || fail "a tool marks tickets as merged now"
    told "Its work is in main" "$(echo "$out" | grep "go)")" ;;
  plan-file) # A plan is written as a file while no Garden runs. The next call finds it.
    shop; mkdir -p .garden/plans; printf '# How\n\nFirst this.\n' > .garden/plans/go.md; hasnt "$(garden ticket go || true)" "First this"; told "Before any agent calls Garden" "$(garden ticket go | grep -c "First this" || true) lines of the plan"
    has "$(agent 'show_ticket {"ticket":"go"}')" "First this"; has "$(garden ticket go || true)" "First this"; told "After show_ticket" "$(garden ticket go | grep "First this")" ;;
  listener-left-out) # Robot runs in a turn, without Garden's listener: nobody sees it run. With it everybody does.
    slow 3s; shop; session 3; out=$(ask 3 'start_run {"app":"shop","agent":"Claude"}'); robot --outputdir out tests > plain.txt & r=$!
    n=0; until [ -s plain.txt ]; do n=$((n+1)); [ $n -lt 300 ] || fail "robot doesn't start"; sleep 0.1; done; sleep 1; kill -0 $r || fail "it was over before anybody could look"; hasnt "$(garden status)" "at test"
    told "The queue, while it runs" "$(garden status | grep "by Claude" | sed 's/, since.*//')"; wait $r
    ask 3 'add_evidence {"app":"shop","output":"out/output.xml"}' >/dev/null; said=$(garden show shop/buy/pay); has "$said" "it ran without Garden's listener"; told "Afterwards" "$(echo "$said" | grep "without Garden")"
    run "$out" & until_status "at test 1 of 1, It pays"; told "With the listener" "$(garden status | grep -o "at test [^;]*" | head -1)"; wait $! ;;
  turn-gone) # Robot runs with Garden's listener after the turn has ended: no test runs.
    shop; session 3; out=$(ask 3 'start_run {"app":"shop","agent":"Claude"}'); ask 3 'end_run {}' >/dev/null
    run "$out"; has "$(cat ran.txt)" "call start_run again"; told "robot, after end_run" "$(grep -o "This run's turn.*" ran.txt | head -1)" ;;
  criteria-gone) # A criterion is taken out. Who takes it out is told what it was, and the ticket keeps showing it.
    shop; agent 'save_ticket {"id":"go","criteria":["People can pay","People get their money back"]}' >/dev/null; green; agent 'check_gates {"ticket":"go"}' >/dev/null; has "$(garden tickets)" "go): 3 of 4"
    out=$(agent 'save_ticket {"id":"go","criteria":["People can pay"]}' 'check_gates {"ticket":"go"}'); has "$out" "People get their money back"; has "$(garden tickets)" "go): 4 of 4"; has "$(garden ticket go || true)" "AC-2 was taken out"
    told "The agent that took AC-2 out" "$(said "$out")"; told "What people see" "$(garden ticket go | grep "was taken out")" ;;
  wrong-pr) # Any address is taken for the pull request. When it can't be read, what was known before counts.
    shop; green; out=$(agent 'check_gates {"ticket":"go"}'); has "$(garden tickets)" "go): 4 of 4"; has "$out" "GitHub didn't say"; hasnt "$(garden ticket go || true)" "GitHub didn't say"
    told "A pull request that isn't there: only the agent is told" "$(echo "$out" | grep -o "GitHub didn.t say[^\"]*")"; told "What people see" "$(garden tickets | grep go)" ;;
  *) fail "no scene $1" ;;
esac
echo "$1: ok"
