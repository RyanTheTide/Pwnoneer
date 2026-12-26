#!/usr/bin/env python3
"""Generate a guest-only GDB trace for the exact stock AirPlay SETUP call."""

import argparse
import hashlib
import json
from pathlib import Path


LIBAIRPLAY_SHA256 = "47df6cf02e25e2a9fc2917b1b3105a524c90091f5c8f981f890fc898e560c88e"


def create(libairplay: Path, socket: Path, output: Path,
           watch_canary: bool = False) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    if any(character.isspace() for character in str(socket)):
        raise ValueError("GDB socket path must contain no whitespace")
    digest = hashlib.sha256(libairplay.read_bytes()).hexdigest()
    if digest != LIBAIRPLAY_SHA256:
        raise ValueError("stock libairplay.so SHA-256 mismatch")
    lines = [
        "set architecture arm",
        "set arm fallback-mode thumb",
        "set pagination off",
        "set confirm off",
        "set debuginfod enabled off",
        "set auto-solib-add off",
        f"set sysroot {libairplay.resolve().parents[2]}",
        "set remotetimeout 12",
        f"target remote | socat - UNIX-CONNECT:{socket}",
        "python",
        "import gdb",
        "maps = gdb.execute('info proc mappings', to_string=True)",
        "rows = [row for row in maps.splitlines() if 'r-xp' in row and row.strip().endswith('/system/lib/libairplay.so')]",
        "if len(rows) != 1: raise RuntimeError('libairplay mapping not unique')",
        "base = int(rows[0].split()[0], 16)",
        "gdb.write('AIRPLAY_BASE ' + hex(base) + '\\n')",
        f"gdb.execute('add-symbol-file {libairplay} ' + hex(base + 0x13ee0), to_string=False)",
        "state = {}",
        "class Before(gdb.Breakpoint):",
        "    def stop(self):",
        "        length = int(gdb.parse_and_eval('$r2'))",
        "        output = int(gdb.parse_and_eval('$r3'))",
        "        sp = int(gdb.parse_and_eval('$sp'))",
        "        byte = bytes(gdb.selected_inferior().read_memory(output + 16, 1))[0]",
        "        state.update(length=length, output=output, sp=sp, before=byte)",
        "        gdb.write('SETUP_DECRYPT_BEFORE length=' + str(length) + ' output=' + hex(output) + ' sp=' + hex(sp) + ' beyond=' + hex(byte) + '\\n')",
        "        return False",
        "class After(gdb.Breakpoint):",
        "    def stop(self):",
        "        output = state.get('output')",
        "        if output is None:",
        "            gdb.write('SETUP_DECRYPT_AFTER_MISSING_BEFORE\\n')",
        "            return True",
        "        byte = bytes(gdb.selected_inferior().read_memory(output + 16, 1))[0]",
        "        result = int(gdb.parse_and_eval('$r0'))",
        "        gdb.write('SETUP_DECRYPT_AFTER result=' + hex(result) + ' beyond=' + hex(byte) + ' changed=' + str(byte != state['before']) + '\\n')",
        "        return True",
        "Before('*' + hex(base + 0x77f8c))",
        "After('*' + hex(base + 0x77f90))",
        "end",
        "continue",
        "echo SETUP_DECRYPT_TRACE_STOP\\n",
        "detach",
        "quit",
    ]
    if watch_canary:
        before = lines.index("        return False")
        lines[before:before] = [
            "        canary = bytes(gdb.selected_inferior().read_memory(output + 156, 4))",
            "        state['canary_before'] = canary",
            "        gdb.write('SETUP_CANARY_BEFORE ' + canary.hex() + '\\n')",
        ]
        after = next(i for i, line in enumerate(lines)
                     if line.startswith("        gdb.write('SETUP_DECRYPT_AFTER result="))
        lines[after + 1:after + 1] = [
            "        canary = bytes(gdb.selected_inferior().read_memory(output + 156, 4))",
            "        gdb.write('SETUP_CANARY_AFTER ' + canary.hex() + ' changed=' + str(canary != state['canary_before']) + '\\n')",
        ]
        actual_return = lines.index("        return True", after + 1)
        lines[actual_return] = "        return False"
        breakpoint_index = lines.index("After('*' + hex(base + 0x77f90))") + 1
        lines[breakpoint_index:breakpoint_index] = [
            "class CanaryFail(gdb.Breakpoint):",
            "    def stop(self):",
            "        gdb.write('SETUP_STACK_CANARY_FAIL_CALL\\n')",
            "        return True",
            "CanaryFail('*' + hex(base + 0x78114))",
        ]
    script = "\n".join(lines) + "\n"
    output.write_text(script)
    return {"libairplay_sha256": digest,
            "script_sha256": hashlib.sha256(script.encode()).hexdigest(),
            "guest_only": True,
            "before_call_site": "0x77f8c", "after_call_site": "0x77f90",
            "watch_canary": watch_canary}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--libairplay", type=Path, required=True)
    parser.add_argument("--socket", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--watch-canary", action="store_true",
                        help="also compare the four-byte stack canary at output+156")
    args = parser.parse_args()
    print(json.dumps(create(args.libairplay, args.socket, args.output,
                            args.watch_canary), indent=2))


if __name__ == "__main__":
    main()
