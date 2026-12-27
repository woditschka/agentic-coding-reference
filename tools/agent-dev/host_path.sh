# host_path.sh — sourced first by the engine and by install.sh, never run.
# It replaces PATH with the entries no session can have written, before either
# script looks a program up.
#
# Every program those scripts name is found through PATH and runs ON THE HOST,
# so no PATH folder may be one the session can write. The working directory is
# such a folder: it is the project, and an activated virtual environment in it
# would hand the next launch its own python3. An entry is dropped when it is no
# absolute path to a directory, or when the way to it leads through the working
# directory. The way is walked one name at a time and every link is followed
# one step at a time, so a link into the project, out of it, or through it is
# seen wherever it sits. The entries that stay are spelled by their physical
# paths.
#
# It sets HOST_PATH_DIRS to those paths and HOST_PATH_WAYS to every folder the
# ways pass. This file and the lines before it in a caller name programs by
# their full path.
# shellcheck shell=bash
# shellcheck disable=SC2034  # the callers read the two names
HOST_PATH_DIRS=(); HOST_PATH_WAYS=()
# More links than any real path chains; a loop of links ends here.
HOST_PATH_LINKS_MOST=40

# Walk an absolute path to its physical folder in walked_dir and list every
# folder passed in walked_ways. Fail when it is no directory, or when it
# passes the folder given second.
walk_host_path(){ # <absolute path> <folder no way may pass>
  local rest="${1#/}" name target links=0
  walked_dir=""; walked_ways=()
  while [ -n "$rest" ]; do
    name="${rest%%/*}"
    case "$rest" in */*) rest="${rest#*/}";; *) rest="";; esac
    case "$name" in
      ""|.) continue;;
      ..) walked_dir="${walked_dir%/*}"; continue;;
    esac
    if [ -L "$walked_dir/$name" ]; then
      links=$((links+1)); [ "$links" -le "$HOST_PATH_LINKS_MOST" ] || return 1
      target="$(/usr/bin/readlink "$walked_dir/$name")" || return 1
      case "$target" in /*) walked_dir=""; target="${target#/}";; esac
      rest="$target${rest:+/$rest}"
      continue
    fi
    walked_dir="$walked_dir/$name"
    [ -d "$walked_dir" ] || return 1
    # The same folder under any spelling: a file system may fold letter case.
    [ "$walked_dir" -ef "$2" ] && return 1
    walked_ways+=("$walked_dir")
  done
  [ -n "$walked_dir" ]
}

kept_path=""; rest_path="${PATH:-}:"; project_dir="$(/bin/pwd -P)"
while [ -n "$rest_path" ]; do
  path_entry="${rest_path%%:*}"; rest_path="${rest_path#*:}"
  case "$path_entry" in /*) ;; *) continue;; esac
  walk_host_path "$path_entry" "$project_dir" || continue
  # A physical path that holds the separator would read as two entries.
  case "$walked_dir" in *:*) continue;; esac
  kept_path="$kept_path${kept_path:+:}$walked_dir"
  HOST_PATH_DIRS+=("$walked_dir")
  HOST_PATH_WAYS+=("${walked_ways[@]}")
done
# An empty PATH would make the shell search the working directory.
PATH="${kept_path:-/usr/bin:/bin}"; export PATH
unset kept_path rest_path project_dir path_entry walked_dir walked_ways
