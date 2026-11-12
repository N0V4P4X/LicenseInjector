# <<LICENSEINJECTOR:HEADER:START>>
# Copyright (C) 2026 Fixture Holder
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
# <<LICENSEINJECTOR:HEADER:END>>

# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Old Holder

echo unmarked
# <<LICENSEINJECTOR:NOTICE:START>>

# ── GPLv3 interactive notice ──────────────────────────────────────────────────

gplv3_notice() {
    echo "Fixture Program  Copyright (C) 2026  Fixture Holder"
    echo "This program comes with ABSOLUTELY NO WARRANTY; for details type 'show w'."
    echo "This is free software, and you are welcome to redistribute it"
    echo "under certain conditions; type 'show c' for details."
}

# Returns 0 (true) if the argument was a license command, 1 otherwise.
# Usage:  gplv3_handle "$user_input" || normal_processing "$user_input"
gplv3_handle() {
    case "${1}" in
        [Ss][Hh][Oo][Ww]" "[Ww])
            cat <<'EOF'
THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY
APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT
HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT
WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE
OF THE PROGRAM IS WITH YOU.  (GPL-3.0-or-later §15)
EOF
            return 0 ;;
        [Ss][Hh][Oo][Ww]" "[Cc])
            cat <<'EOF'
You may convey verbatim copies of the Program's source code as you
receive it, in any medium, provided that you conspicuously and
appropriately publish on each copy an appropriate copyright notice and
disclaimer of warranty. (See GPL-3.0 §4-6 for full conditions.)
Full license: <https://www.gnu.org/licenses/gpl-3.0.html>
EOF
            return 0 ;;
        *)
            return 1 ;;
    esac
}

# ─────────────────────────────────────────────────────────────────────────────
# <<LICENSEINJECTOR:NOTICE:END>>
