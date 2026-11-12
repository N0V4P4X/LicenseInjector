#!/usr/bin/env node
/*
 * <<LICENSEINJECTOR:HEADER:START>>
 */
/*
 * Copyright (C) 2026 Fixture Holder
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 */
/*
 * <<LICENSEINJECTOR:HEADER:END>>
 */

console.log('js');
/*
 * <<LICENSEINJECTOR:NOTICE:START>>
 */

// ── GPLv3 interactive notice ─────────────────────────────────────────────────

const _GPLv3_WARRANTY =
  "THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY\n" +
  "APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT\n" +
  'HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT\n' +
  "WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT\n" +
  "LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A\n" +
  "PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE\n" +
  "OF THE PROGRAM IS WITH YOU.  (GPL-3.0-or-later §15)";

const _GPLv3_CONDITIONS =
  "You may convey verbatim copies of the Program's source code as you\n" +
  "receive it, in any medium, provided that you conspicuously and\n" +
  "appropriately publish on each copy an appropriate copyright notice and\n" +
  "disclaimer of warranty. (See GPL-3.0 §4-6 for full conditions.)\n" +
  "Full license: <https://www.gnu.org/licenses/gpl-3.0.html>";

/**
 * Print the short GPLv3 startup notice. Call this at program startup.
 */
function gplv3Notice() {
  console.log("Fixture Program  Copyright (C) 2026  Fixture Holder");
  console.log("This program comes with ABSOLUTELY NO WARRANTY; for details type 'show w'.");
  console.log("This is free software, and you are welcome to redistribute it");
  console.log("under certain conditions; type 'show c' for details.");
}

/**
 * Check whether `cmd` is a GPLv3 license command and handle it.
 * Returns true if the command was consumed.
 * @param {string} cmd
 * @returns {boolean}
 */
function gplv3Handle(cmd) {
  switch (cmd.trim().toLowerCase()) {
    case "show w": console.log(_GPLv3_WARRANTY);    return true;
    case "show c": console.log(_GPLv3_CONDITIONS);  return true;
    default:       return false;
  }
}

// ─────────────────────────────────────────────────────────────────────────────
/*
 * <<LICENSEINJECTOR:NOTICE:END>>
 */
