#!/bin/sh
# prove.sh - run the checks of a trust contract and report what each one showed.
#
# Usage (from the repository root):
#   SANDBOX=capstone sh 11-capstone/code/prove.sh 11-capstone/code/helpdesk.contract
#   SANDBOX=capstone sh 11-capstone/code/prove.sh -o evidence.txt my.contract
#   SANDBOX=capstone sh 11-capstone/code/prove.sh -n my.contract    (read it, run nothing)
#
# A contract is a text file of claims, with a blank line between them:
#
#   question: 3
#   claim: A host with no rule is blocked
#   run: sbx exec $SANDBOX -- curl -s -o /dev/null -m 20 -w '%{http_code}' https://example.com
#   expect: 403
#
#   question: 1
#   claim: Docker built the sandbox and its proxy
#   trust: I did not read that code
#
# question   1 to 4, the four questions of the course.
# claim      One sentence that can be true or false.
# run        A command for your own shell, on your host. It is run with sh -c.
# expect     The claim is PROVEN when the command prints exactly this.
# expect-has The claim is PROVEN when what the command prints contains this.
# trust      There is no check. The report lists the claim as ON TRUST.
# needs: VAR A variable of your environment that the contract uses. Nothing runs
#            when it is not set. The report prints its value, so it is for a
#            name, like the name of a sandbox, and never for a secret.
#
# Only what the command prints counts, never its exit status, and a command
# that prints nothing never proves a claim. So when sbx is not running, or the
# sandbox does not exist, a check that needs them is BROKEN: silence is not
# evidence. Write the expected answer so that a failure cannot print it.
#
# The contract is read once, before anything runs: a command cannot change the
# claims that are checked after it.
#
# A contract runs commands on your machine. Read one before you run it, as you
# would read a script.
#
# Exit status: 0 when no check failed, 1 when at least one did, 2 when the
# contract cannot be read as written or the report cannot be written. With 2,
# no command was run.

set -u
# Git Bash on Windows would rewrite arguments such as /run/sandbox/source.
export MSYS_NO_PATHCONV=1

usage() {
  echo "usage: sh prove.sh [-n] [-o REPORT] CONTRACT" >&2
  exit 2
}

REPORT="" READ_ONLY=no
while [ $# -gt 0 ]; do
  case $1 in
    -o)
      [ $# -ge 2 ] || usage
      case $2 in ""|-*) usage ;; esac
      REPORT=$2
      shift 2
      ;;
    -n) READ_ONLY=yes; shift ;;
    *) break ;;
  esac
done
[ $# -eq 1 ] || usage
CONTRACT=$1
if [ ! -f "$CONTRACT" ] || [ ! -r "$CONTRACT" ]; then
  echo "prove.sh: cannot read $CONTRACT" >&2
  exit 2
fi
# shellcheck disable=SC3013  # -ef is not in POSIX; dash, bash, ksh and BusyBox have it
if [ -n "$REPORT" ] && [ -e "$REPORT" ] && [ "$REPORT" -ef "$CONTRACT" ]; then
  echo "prove.sh: the report would overwrite the contract" >&2
  exit 2
fi

ERR=$(mktemp) || exit 2
COPY=$(mktemp) || exit 2
trap 'rm -f "$ERR" "$COPY"' EXIT
# The copy is what gets checked and run.
cat "$CONTRACT" >"$COPY" || exit 2

say() {
  printf '%s\n' "$*"
  if [ -n "$REPORT" ]; then printf '%s\n' "$*" >>"$REPORT"; fi
}

bad() {
  printf 'prove.sh: %s: line %s: %s\n' "$CONTRACT" "$1" "$2" >&2
  exit 2
}

question_text() {
  case $1 in
    1) echo "1. What am I trusting?" ;;
    2) echo "2. What can the agent see?" ;;
    3) echo "3. Where can it connect?" ;;
    4) echo "4. What does this not protect?" ;;
  esac
}

reset_block() {
  b_line=0 b_seen="" b_question="" b_claim="" b_run="" b_expect="" b_has="" b_trust=""
}

# Is the block well formed? Called for every block before anything runs.
check_block() {
  [ -n "$b_claim" ] || bad "$b_line" "this block has no claim"
  case $b_question in
    1|2|3|4) ;;
    *) bad "$b_line" "question must be 1, 2, 3 or 4" ;;
  esac
  if [ -n "$b_trust" ]; then
    [ -z "$b_run$b_expect$b_has" ] || bad "$b_line" "a claim has a check (run) or is on trust, not both"
    return 0
  fi
  [ -n "$b_run" ] || bad "$b_line" "a claim needs run, or trust when there is no check"
  if [ -n "$b_expect" ] && [ -n "$b_has" ]; then
    bad "$b_line" "use expect or expect-has, not both"
  fi
  [ -n "$b_expect$b_has" ] || bad "$b_line" "run needs expect or expect-has"
}

# Run one block and report it.
run_block() {
  if [ "$heading" != "$b_question" ]; then
    heading=$b_question
    say ""
    say "$(question_text "$b_question")"
  fi
  if [ -n "$b_trust" ]; then
    on_trust=$((on_trust + 1))
    say "  ON TRUST  $b_claim"
    say "            because:  $b_trust"
    return 0
  fi
  # The command gets no standard input: sbx exec reads it. It does not get the
  # contract either (descriptor 3). Blank lines before the first printed line
  # and spaces around the output are dropped.
  out=$(sh -c "$b_run" </dev/null 3<&- 2>"$ERR" | sed -e 's/[[:space:]]*$//' -e '/./,$!d' | sed -e '1s/^[[:space:]]*//')
  ok=no
  if [ -n "$out" ]; then
    if [ -n "$b_expect" ]; then
      [ "$out" = "$b_expect" ] && ok=yes
    else
      case $out in *"$b_has"*) ok=yes ;; esac
    fi
  fi
  if [ "$ok" = yes ]; then
    proven=$((proven + 1))
    say "  PROVEN    $b_claim"
    return 0
  fi
  broken=$((broken + 1))
  say "  BROKEN    $b_claim"
  say "            ran:      $b_run"
  if [ -n "$b_expect" ]; then
    say "            expected: $b_expect"
  else
    say "            expected: something with $b_has"
  fi
  if [ -n "$out" ]; then
    lines=$(printf '%s\n' "$out" | wc -l | tr -d ' ')
    first=$(printf '%s\n' "$out" | sed -n 1p)
    if [ "$lines" -gt 1 ]; then first="$first (and $((lines - 1)) more lines)"; fi
    say "            got:      $first"
  else
    say "            got:      nothing"
    first=$(tr -d '\r' <"$ERR" | sed -n 1p)
    if [ -n "$first" ]; then say "            error:    $first"; fi
  fi
}

end_block() {
  [ -n "$b_seen" ] || return 0
  if [ "$mode" = check ]; then
    check_block
    claims=$((claims + 1))
    if [ -n "$b_trust" ]; then trusted=$((trusted + 1)); fi
  elif [ "$b_question" = "$only" ]; then
    run_block
  fi
  reset_block
}

# Read the copy of the contract once. mode is "check" (validate, run nothing)
# or "run" (run the claims of question $only).
walk() {
  mode=$1 only=${2-}
  n=0
  reset_block
  while IFS= read -r line <&3 || [ -n "$line" ]; do
    n=$((n + 1))
    line=${line#"${line%%[![:space:]]*}"}
    line=${line%"${line##*[![:space:]]}"}
    case $line in
      "#"*) continue ;;
      "") end_block; continue ;;
    esac
    case $line in
      *:*) ;;
      *) bad "$n" "expected 'key: value'" ;;
    esac
    key=${line%%:*}
    val=${line#*:}
    val=${val#"${val%%[![:space:]]*}"}
    if [ "$key" = needs ]; then
      [ "$mode" = check ] || continue
      case $val in
        ""|[0-9]*|*[!A-Za-z0-9_]*) bad "$n" "needs: wants the name of one variable" ;;
      esac
      # Ask a new shell: only a variable of the environment reaches the commands.
      v=$(sh -c "printf '%s' \"\${$val-}\"")
      [ -n "$v" ] || bad "$n" "set $val first, for example: $val=name sh prove.sh ..."
      needed="$needed $val=$v"
      continue
    fi
    [ -n "$val" ] || bad "$n" "$key has no value"
    case " $b_seen " in
      *" $key "*) bad "$n" "$key appears twice in one claim: is a blank line missing?" ;;
    esac
    [ -n "$b_seen" ] || b_line=$n
    b_seen="$b_seen $key"
    case $key in
      question) b_question=$val ;;
      claim) b_claim=$val ;;
      run) b_run=$val ;;
      expect) b_expect=$val ;;
      expect-has) b_has=$val ;;
      trust) b_trust=$val ;;
      *) bad "$n" "unknown key '$key'" ;;
    esac
  done 3<"$COPY"
  end_block
}

claims=0 trusted=0 needed=""
walk check
[ "$claims" -gt 0 ] || { echo "prove.sh: $CONTRACT: no claims" >&2; exit 2; }
if [ "$READ_ONLY" = yes ]; then
  echo "$CONTRACT: $claims claims, $((claims - trusted)) with a check, $trusted on trust. Nothing was run."
  exit 0
fi

if [ -n "$REPORT" ]; then
  # In a subshell: in some shells a redirection that fails ends the script.
  (: >"$REPORT") 2>/dev/null || { echo "prove.sh: cannot write $REPORT" >&2; exit 2; }
fi
proven=0 broken=0 on_trust=0 heading=""
say "Trust contract: $CONTRACT"
say "Run: $(date -u '+%Y-%m-%d %H:%M UTC') on $(uname -sm)"
if [ -n "$needed" ]; then say "With:$needed"; fi
for q in 1 2 3 4; do
  walk run "$q"
done
say ""
say "$proven proven, $broken broken, $on_trust on trust"
if [ "$broken" -gt 0 ]; then
  say "The contract does not hold as written."
  exit 1
fi
exit 0
