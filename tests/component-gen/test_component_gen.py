#!/usr/bin/env python3

import copy
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from jsonschema import Draft202012Validator


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOL_DIR = ROOT / "tools" / "component-gen"
TOOL = TOOL_DIR / "component_gen.py"
SPEC = ROOT / "contracts" / "file-provider.json"
POLICY = ROOT / "contracts" / "policy" / "file-provider-admission.json"
# This value models the operator/loader's out-of-band trust anchor.  Tests must
# not silently derive it from a candidate policy.
TRUSTED_POLICY_HASH = "sha256:ff90f2d1a696813feba062600d9c833ecb7d6508bab7718aef0a0ec255bb45fb"

sys.path.insert(0, str(TOOL_DIR))
module_spec = importlib.util.spec_from_file_location("ebpfos_component_gen", TOOL)
component_gen = importlib.util.module_from_spec(module_spec)
assert module_spec.loader is not None
module_spec.loader.exec_module(component_gen)
import elf_audit  # noqa: E402  (loaded from TOOL_DIR above)
import admission_wire  # noqa: E402


RUNTIME_PRODUCTION_POLICY = (
    ROOT / "contracts" / "policy" / "file-provider-runtime-production.json"
)
RUNTIME_FAULT_TEST_POLICY = (
    ROOT / "contracts" / "policy" / "file-provider-runtime-fault-test.json"
)
RUNTIME_POLICY_SCHEMA = (
    ROOT / "contracts" / "schema" / "runtime-admission-policy.schema.json"
)
TRUSTED_RUNTIME_PRODUCTION_HASH = (
    "sha256:05528b7df3706a6ecc4c2168c01cbad8d5353e9c46ab3e482763df0b225f278a"
)
TRUSTED_RUNTIME_FAULT_TEST_HASH = (
    "sha256:40f6ac8b59bd88041a6cb945cfd2fccf47c33c14462bc14793be00e9e3f7a494"
)


class ComponentGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.contract = component_gen.load_contract(SPEC)
        self.policy = component_gen.load_contract(POLICY)

    def assert_invalid(self, contract, message):
        with self.assertRaisesRegex(component_gen.ContractError, message):
            component_gen.validate_contract(contract)

    def assert_policy_rejects(self, contract, message, policy=None, policy_hash=None):
        with self.assertRaisesRegex(component_gen.ContractError, message):
            component_gen.validate_contract_against_policy(
                contract,
                self.policy if policy is None else policy,
                TRUSTED_POLICY_HASH if policy_hash is None else policy_hash,
                ROOT,
            )

    @staticmethod
    def leaf(**updates):
        value = {
            "id": 1,
            "name": "word-primitive",
            "semantic_hash": "sha256:" + "1" * 64,
            "inputs": [{"id": 1, "name": "value", "type": {"kind": "u64"}}],
            "outputs": [{"id": 1, "name": "result", "type": {"kind": "u64"}}],
            "effects": [],
            "max_instructions": 8,
            "architectures": ["x86_64"],
        }
        value.update(updates)
        return value

    def test_draft_2020_12_schemas_validate_the_contract_and_policy(self):
        pairs = [
            (
                ROOT / "contracts" / "schema" / "component-contract.schema.json",
                SPEC,
            ),
            (
                ROOT / "contracts" / "schema" / "admission-policy.schema.json",
                POLICY,
            ),
            (RUNTIME_POLICY_SCHEMA, RUNTIME_PRODUCTION_POLICY),
            (RUNTIME_POLICY_SCHEMA, RUNTIME_FAULT_TEST_POLICY),
        ]
        for schema_path, instance_path in pairs:
            with self.subTest(schema=schema_path.name):
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
                instance = json.loads(instance_path.read_text(encoding="utf-8"))
                Draft202012Validator.check_schema(schema)
                Draft202012Validator(schema).validate(instance)

    def test_schemas_and_semantic_validators_share_fail_closed_boundaries(self):
        contract_schema = json.loads(
            (ROOT / "contracts" / "schema" / "component-contract.schema.json").read_text(
                encoding="utf-8"
            )
        )
        contract = copy.deepcopy(self.contract)
        second_map = copy.deepcopy(contract["providers"][0]["maps"][0])
        second_map.update({"id": 2, "name": "other", "symbol": "other_state"})
        contract["providers"][0]["maps"].append(second_map)
        self.assertTrue(list(Draft202012Validator(contract_schema).iter_errors(contract)))
        self.assert_invalid(contract, "exactly one map")

        policy_schema = json.loads(
            (ROOT / "contracts" / "schema" / "admission-policy.schema.json").read_text(
                encoding="utf-8"
            )
        )
        policy = copy.deepcopy(self.policy)
        policy["assembly_leaves"].append(self.leaf())
        self.assertTrue(list(Draft202012Validator(policy_schema).iter_errors(policy)))
        with self.assertRaisesRegex(component_gen.ContractError, "no proof verifier"):
            component_gen.validate_policy(policy)

    def test_current_contract_policy_origins_and_real_elf_gate(self):
        self.assertEqual(component_gen.content_hash(self.policy), TRUSTED_POLICY_HASH)
        component_gen.validate_contract(self.contract)
        component_gen.validate_policy(self.policy)
        self.assertEqual(
            [group["id"] for group in self.contract["source_checks"]["groups"]],
            ["components", "linux-uapi"],
        )
        component_gen.check_sources(
            self.contract, self.policy, TRUSTED_POLICY_HASH, ROOT
        )

    def test_generation_is_byte_deterministic_and_elf_hash_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = pathlib.Path(temporary)
            first = temporary_path / "first"
            second = temporary_path / "second"
            component_gen.generate_contract(
                self.contract, self.policy, TRUSTED_POLICY_HASH, ROOT, first
            )
            component_gen.generate_contract(
                self.contract, self.policy, TRUSTED_POLICY_HASH, ROOT, second
            )
            first_files = sorted(path.name for path in first.iterdir())
            second_files = sorted(path.name for path in second.iterdir())
            self.assertEqual(first_files, second_files)
            self.assertEqual(len(first_files), 6)
            for filename in first_files:
                self.assertEqual(
                    (first / filename).read_bytes(), (second / filename).read_bytes()
                )
            manifest = json.loads(
                (first / "file-provider.manifest.json").read_text(encoding="utf-8")
            )
            load_check = json.loads(
                (first / "file-provider.load-check.json").read_text(encoding="utf-8")
            )
            header = (first / "file-provider.contract.h").read_text(encoding="ascii")
            self.assertEqual(load_check["artifact_kind"], "host-admission-package")
            self.assertTrue(load_check["host_admission_complete"])
            self.assertFalse(load_check["runtime_enrollment_complete"])
            self.assertEqual(manifest["contract_hash"], load_check["contract_hash"])
            self.assertEqual(manifest["policy_hash"], TRUSTED_POLICY_HASH)
            self.assertEqual(load_check["policy"]["hash"], TRUSTED_POLICY_HASH)
            self.assertIn(TRUSTED_POLICY_HASH, header)
            self.assertEqual(
                load_check["build_provenance"]["source_check_profiles"],
                self.policy["source_check_profiles"],
            )
            self.assertEqual(
                component_gen.canonicalize_contract(load_check["authority"]),
                component_gen.canonicalize_contract(self.policy["authority"]),
            )
            expected_elf = {
                provider["name"]: provider["expected_elf_sha256"]
                for provider in self.policy["providers"]
            }
            for provider in load_check["providers"]:
                object_record = provider["object"]
                object_path = first / object_record["file"]
                self.assertNotIn(os.fsencode(ROOT), object_path.read_bytes())
                self.assertEqual(
                    elf_audit.sha256_file(object_path), object_record["sha256"]
                )
                self.assertEqual(object_record["sha256"], expected_elf[provider["name"]])
                self.assertEqual(
                    provider["elf_audit"]["elf_sha256"], object_record["sha256"]
                )
                self.assertFalse(provider["elf_audit"]["native_blob_allowed"])
                self.assertEqual(provider["assembly_leaves"], [])
                self.assertEqual(
                    provider["budget_enforcement"]["max_stack_bytes"][
                        "runtime_status"
                    ],
                    "enrollment-required",
                )

    def test_final_elf_sections_symbols_maps_btf_helpers_and_relocs_are_enforced(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = pathlib.Path(temporary) / "work"
            _, _, objects, _ = component_gen._perform_admission(
                self.contract,
                self.policy,
                TRUSTED_POLICY_HASH,
                ROOT,
                work,
            )
            policy_provider = self.policy["providers"][0]
            trusted = component_gen._audit_provider_policy(policy_provider)
            clang = elf_audit.resolve_pinned_tool(
                self.policy["toolchain"]["clang"]["executable"],
                self.policy["toolchain"]["clang"]["sha256"],
            )
            self.assertTrue(clang.is_file())
            bpftool = elf_audit.resolve_pinned_tool(
                self.policy["toolchain"]["bpftool"]["executable"],
                self.policy["toolchain"]["bpftool"]["sha256"],
            )
            object_path = objects["file-v1"]
            parsed = elf_audit.parse_elf(object_path)
            relocs = [
                reloc
                for reloc in parsed["relocations"]
                if reloc["target"] == trusted["program"]["section"]
            ]
            self.assertEqual(
                [(item["type"], item["symbol"]) for item in relocs],
                [(1, trusted["maps"][0]["symbol"])],
            )

            mutants = []
            wrong_section = copy.deepcopy(trusted)
            wrong_section["program"]["section"] = "syscall/not-the-program"
            mutants.append((wrong_section, "lacks required section"))
            wrong_symbol = copy.deepcopy(trusted)
            wrong_symbol["program"]["symbol"] = "not_the_program"
            mutants.append((wrong_symbol, "global function inventory"))
            wrong_map_symbol = copy.deepcopy(trusted)
            wrong_map_symbol["maps"][0]["symbol"] = "missing_map"
            mutants.append((wrong_map_symbol, "global object inventory"))
            wrong_map_type = copy.deepcopy(trusted)
            wrong_map_type["maps"][0]["type_id"] = 1
            mutants.append((wrong_map_type, "BTF map tuple mismatch"))
            wrong_helpers = copy.deepcopy(trusted)
            wrong_helpers["allowed_helpers"] = []
            mutants.append((wrong_helpers, "helper/kfunc/subprogram inventory"))
            for mutant, message in mutants:
                with self.subTest(message=message), self.assertRaisesRegex(
                    elf_audit.ElfAuditError, message
                ):
                    elf_audit.audit_bpf_object(
                        object_path,
                        mutant,
                        self.contract["abi"]["context"],
                        bpftool,
                        ROOT,
                    )

            wrong_context = copy.deepcopy(self.contract["abi"]["context"])
            wrong_context["fields"][0]["offset"] += 8
            with self.assertRaisesRegex(elf_audit.ElfAuditError, "BTF context layout"):
                elf_audit.audit_bpf_object(
                    object_path, trusted, wrong_context, bpftool, ROOT
                )

            relocation_section = next(
                section
                for section in parsed["sections"]
                if section["type"] in {elf_audit.SHT_REL, elf_audit.SHT_RELA}
                and parsed["sections"][section["info"]]["name"]
                == trusted["program"]["section"]
            )
            mutated_bytes = bytearray(object_path.read_bytes())
            info_offset = relocation_section["offset"] + 8
            original_info = struct.unpack_from("<Q", mutated_bytes, info_offset)[0]
            struct.pack_into("<Q", mutated_bytes, info_offset, (original_info & ~0xFFFFFFFF) | 2)
            bad_relocation = pathlib.Path(temporary) / "bad-relocation.o"
            bad_relocation.write_bytes(mutated_bytes)
            with self.assertRaisesRegex(elf_audit.ElfAuditError, "R_BPF_64_64"):
                elf_audit.audit_bpf_object(
                    bad_relocation,
                    trusted,
                    self.contract["abi"]["context"],
                    bpftool,
                    ROOT,
                )

    def test_external_policy_hash_rejects_coordinated_authority_redefinition(self):
        contract = copy.deepcopy(self.contract)
        policy = copy.deepcopy(self.policy)
        contract["authority"]["capabilities"][0]["effects"].append("mmio")
        policy["authority"]["capabilities"][0]["effects"].append("mmio")
        policy["contract_constraints"]["authority_hash"] = component_gen.content_hash(
            policy["authority"]
        )
        component_gen.validate_contract(contract)
        component_gen.validate_policy(policy)
        self.assert_policy_rejects(contract, "external policy hash mismatch", policy=policy)

    def test_wrong_policy_hash_is_rejected(self):
        self.assert_policy_rejects(
            self.contract,
            "external policy hash mismatch",
            policy_hash="sha256:" + "0" * 64,
        )

    def test_pinned_origin_digest_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            for origin in self.policy["origins"]:
                destination = root / origin["path"]
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / origin["path"], destination)
            source = root / self.policy["origins"][0]["path"]
            source.write_bytes(source.read_bytes() + b"\n")
            with self.assertRaisesRegex(component_gen.ContractError, "origin digest mismatch"):
                component_gen.validate_contract_against_policy(
                    self.contract, self.policy, TRUSTED_POLICY_HASH, root
                )

    def test_admission_uses_one_private_origin_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            live_root = pathlib.Path(temporary) / "live"
            for origin in self.policy["origins"]:
                destination = live_root / origin["path"]
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / origin["path"], destination)

            original_snapshot = component_gen._snapshot_policy_origins
            live_uapi = live_root / "kernel/include/uapi/linux/ebpfos.h"

            def snapshot_then_poison(policy, source_root, work_dir):
                snapshot = original_snapshot(policy, source_root, work_dir)
                live_uapi.write_bytes(
                    live_uapi.read_bytes() + b"\n#error LIVE_ROOT_REOPENED\n"
                )
                return snapshot

            with mock.patch.object(
                component_gen,
                "_snapshot_policy_origins",
                side_effect=snapshot_then_poison,
            ):
                component_gen.check_sources(
                    self.contract,
                    self.policy,
                    TRUSTED_POLICY_HASH,
                    live_root,
                )
            self.assertIn(b"LIVE_ROOT_REOPENED", live_uapi.read_bytes())

    def test_source_check_rejects_an_incomplete_trusted_dependency_closure(self):
        policy = copy.deepcopy(self.policy)
        policy["source_check_profiles"]["linux-uapi"]["dependencies"].remove(
            "kernel/include/uapi/linux/stddef.h"
        )
        mutant_policy_hash = component_gen.content_hash(policy)
        component_gen.validate_policy(policy)
        with self.assertRaisesRegex(
            component_gen.ContractError, "trusted dependency closure mismatch"
        ):
            component_gen.check_sources(
                self.contract,
                policy,
                mutant_policy_hash,
                ROOT,
            )

    def test_generated_source_check_headers_cannot_shadow_trusted_inputs(self):
        overlap = copy.deepcopy(self.policy)
        overlap["source_check_profiles"]["components"]["generated_headers"] = [
            {
                "path": "components/file/file_v1.h",
                "sha256": "sha256:" + "0" * 64,
                "content": "",
            }
        ]
        with self.assertRaisesRegex(component_gen.ContractError, "must not overlap"):
            component_gen.validate_policy(overlap)

        duplicate = copy.deepcopy(self.policy)
        duplicate["source_check_profiles"]["components"]["generated_headers"] = [
            copy.deepcopy(
                duplicate["source_check_profiles"]["linux-uapi"][
                    "generated_headers"
                ][0]
            )
        ]
        with self.assertRaisesRegex(component_gen.ContractError, "globally unique"):
            component_gen.validate_policy(duplicate)

    def test_trusted_schema_registry_is_bijective(self):
        policy = copy.deepcopy(self.policy)
        policy["providers"][1]["contract"]["runtime_schema_hash"] = policy["providers"][0][
            "contract"
        ]["runtime_schema_hash"]
        with self.assertRaisesRegex(
            component_gen.ContractError, "one runtime ID to multiple full schema SHAs"
        ):
            component_gen.validate_policy(policy)
        policy = copy.deepcopy(self.policy)
        policy["providers"][1]["contract"]["schema_hash"] = policy["providers"][0][
            "contract"
        ]["schema_hash"]
        with self.assertRaisesRegex(
            component_gen.ContractError, "one full schema SHA to multiple runtime IDs"
        ):
            component_gen.validate_policy(policy)

    def test_recomputed_schema_sha_cannot_reuse_runtime_id(self):
        contract = copy.deepcopy(self.contract)
        state = contract["providers"][0]["concrete_state"]
        state["fields"][0]["type"]["max_length"] += 8
        state["schema_hash"] = component_gen.state_schema_hash(state)
        component_gen.validate_contract(contract)
        self.assert_policy_rejects(contract, "provider declaration does not match trusted policy")

    def test_equal_valued_but_wrong_source_symbol_role_is_rejected(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["maps"][0]["source_tuple"]["key_size"] = (
            "EBPFOS_FILE_F_SHADOW"
        )
        component_gen.validate_contract(contract)
        self.assert_policy_rejects(contract, "provider declaration does not match trusted policy")

    def test_candidate_cannot_under_declare_elf_derived_effects(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["effects"] = []
        component_gen.validate_contract(contract)
        self.assert_policy_rejects(contract, "provider declaration does not match trusted policy")

    def test_required_linux_uapi_group_cannot_be_deleted(self):
        contract = copy.deepcopy(self.contract)
        components_group, linux_group = contract["source_checks"]["groups"]
        existing = {item["name"] for item in components_group["constants"]}
        for item in linux_group["constants"]:
            if item["name"] not in existing:
                components_group["constants"].append(copy.deepcopy(item))
                existing.add(item["name"])
        contract["source_checks"]["groups"] = [components_group]
        for provider in contract["providers"]:
            del provider["runtime_schema_symbols"]["linux-uapi"]
            for map_spec in provider["maps"]:
                map_spec["source_tuple"]["group"] = "components"
        component_gen.validate_contract(contract)
        with self.assertRaisesRegex(component_gen.ContractError, "trusted policy"):
            component_gen.validate_contract_against_policy(
                contract, self.policy, TRUSTED_POLICY_HASH, ROOT
            )

    def test_default_policy_rejects_even_structurally_valid_assembly_leaf(self):
        policy = copy.deepcopy(self.policy)
        policy["assembly_leaves"].append(
            {
                **self.leaf(),
                "proof_status": "missing",
                "proof_hash": "sha256:" + "2" * 64,
                "lowered_code_hash": "sha256:" + "3" * 64,
            }
        )
        with self.assertRaisesRegex(component_gen.ContractError, "no proof verifier"):
            component_gen.validate_policy(policy)

    def test_controlled_llvm_path_rejects_token_paste_and_header_assembly(self):
        clang = elf_audit.resolve_pinned_tool(
            self.policy["toolchain"]["clang"]["executable"],
            self.policy["toolchain"]["clang"]["sha256"],
        )
        toolchain = {
            "cflags": ["-target", "bpf", "-O2", "-g", "-Wall", "-Wextra", "-Werror"],
            "ir_cflags": ["-target", "bpf", "-O2", "-g"],
            "include_dirs": [],
        }
        cases = {
            "token-paste": (
                "#define CAT(a,b) a##b\n"
                "int provider(int x) { CAT(__as,m__)(\"r0 = r0\"); return x; }\n",
                {},
            ),
            "header": (
                '#include "leaf.h"\nint provider(int x) { return leaf(x); }\n',
                {
                    "leaf.h": (
                        "static __inline int leaf(int x) { "
                        '__asm__("r0 = r0"); return x; }\n'
                    )
                },
            ),
        }
        for name, (source, headers) in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = pathlib.Path(temporary)
                (root / "provider.c").write_text(source, encoding="utf-8")
                for filename, text in headers.items():
                    (root / filename).write_text(text, encoding="utf-8")
                dependencies = ["provider.c", *headers]
                provider = {
                    "name": "asm-provider",
                    "source": "provider.c",
                    "dependencies": dependencies,
                }
                work = root / "work"
                work.mkdir()
                with self.assertRaisesRegex(
                    elf_audit.ElfAuditError, "LLVM IR contains inline/module assembly"
                ):
                    elf_audit.build_bpf_object(
                        provider, toolchain, root, work, clang
                    )

    def test_failure_leaves_no_output_or_staging_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = pathlib.Path(temporary)
            output = parent / "result"
            command = [
                sys.executable,
                str(TOOL),
                "generate",
                str(SPEC),
                "--policy",
                str(POLICY),
                "--expected-policy-hash",
                TRUSTED_POLICY_HASH,
                "--source-root",
                str(ROOT),
                "--clang",
                "/bin/false",
                "--output-dir",
                str(output),
            ]
            result = subprocess.run(command, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("tool digest mismatch", result.stderr)
            self.assertFalse(os.path.lexists(output))
            self.assertEqual(list(parent.glob(".result.stage-*")), [])

    def test_compiler_failure_after_staging_leaves_zero_artifacts(self):
        policy = copy.deepcopy(self.policy)
        policy["toolchain"]["cflags"].append("-fcomponent-gen-invalid-test-flag")
        broken_policy_hash = component_gen.content_hash(policy)
        with tempfile.TemporaryDirectory() as temporary:
            parent = pathlib.Path(temporary)
            output = parent / "result"
            with self.assertRaisesRegex(elf_audit.ElfAuditError, "LLVM IR build"):
                component_gen.generate_contract(
                    self.contract,
                    policy,
                    broken_policy_hash,
                    ROOT,
                    output,
                )
            self.assertFalse(os.path.lexists(output))
            self.assertEqual(list(parent.glob(".result.stage-*")), [])

    def test_wrong_final_elf_digest_is_rejected_after_full_audit(self):
        policy = copy.deepcopy(self.policy)
        policy["providers"][0]["expected_elf_sha256"] = "sha256:" + "0" * 64
        mutant_policy_hash = component_gen.content_hash(policy)
        with tempfile.TemporaryDirectory() as temporary:
            parent = pathlib.Path(temporary)
            output = parent / "result"
            with self.assertRaisesRegex(component_gen.ContractError, "final ELF digest mismatch"):
                component_gen.generate_contract(
                    self.contract,
                    policy,
                    mutant_policy_hash,
                    ROOT,
                    output,
                )
            self.assertFalse(os.path.lexists(output))
            self.assertEqual(list(parent.glob(".result.stage-*")), [])

    def test_atomic_publication_never_replaces_a_raced_in_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = pathlib.Path(temporary)
            stage = parent / "stage"
            destination = parent / "result"
            stage.mkdir()
            destination.write_text("owner data\n", encoding="utf-8")
            with self.assertRaisesRegex(component_gen.ContractError, "appeared"):
                component_gen._publish_directory_no_replace(stage, destination)
            self.assertEqual(destination.read_text(encoding="utf-8"), "owner data\n")
            self.assertTrue(stage.is_dir())

    def test_cli_makes_source_root_policy_and_elf_admission_mandatory(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = pathlib.Path(temporary) / "result"
            result = subprocess.run(
                [
                    sys.executable,
                    str(TOOL),
                    "generate",
                    str(SPEC),
                    "--policy",
                    str(POLICY),
                    "--expected-policy-hash",
                    TRUSTED_POLICY_HASH,
                    "--output-dir",
                    str(output),
                ],
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("--source-root", result.stderr)
            self.assertFalse(output.exists())

    def test_rejects_unknown_effect(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["effects"].append("time.travel")
        self.assert_invalid(contract, "unknown effect")

    def test_rejects_authority_amplification(self):
        contract = copy.deepcopy(self.contract)
        contract["authority"]["capabilities"].append(
            {"id": 99, "name": "file.hidden", "effects": []}
        )
        contract["authority"]["ceiling"].append("file.hidden")
        contract["providers"][1]["capabilities"].append("file.hidden")
        self.assert_invalid(contract, "authority amplification")

    def test_rejects_concrete_schema_hash_drift(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["concrete_state"]["fields"][2]["type"] = {
            "kind": "u64"
        }
        self.assert_invalid(contract, "schema/hash drift")

    def test_rejects_runtime_schema_source_drift(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["concrete_state"]["runtime_schema_hash"] = (
            "0xc63b53e891db458f"
        )
        self.assert_invalid(contract, "runtime schema/source drift")

    def test_rejects_method_id_source_drift(self):
        contract = copy.deepcopy(self.contract)
        contract["methods"][0]["id"] = 8
        contract["resources"][0]["method_ids"][0] = 8
        self.assert_invalid(contract, "method/source drift")

    def test_rejects_map_tuple_source_drift(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["maps"][0]["value_size"] += 1
        contract["providers"][0]["budgets"]["max_map_bytes"] += 131073
        self.assert_invalid(contract, "map tuple/source drift")

    def test_rejects_opaque_native_blob(self):
        contract = copy.deepcopy(self.contract)
        leaf = self.leaf()
        leaf["raw_blob"] = "90c3"
        contract["providers"][0]["assembly_leaves"].append(leaf)
        self.assert_invalid(contract, "opaque assembly/native blob")

    def test_rejects_unbounded_assembly_leaf(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["assembly_leaves"].append(
            self.leaf(max_instructions=65)
        )
        self.assert_invalid(contract, "bounded assembly leaves")

    def test_rejects_unknown_assembly_architecture(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["assembly_leaves"].append(
            self.leaf(architectures=["mystery64"])
        )
        self.assert_invalid(contract, "unknown architecture")

    def test_rejects_second_map_until_kernel_enrollment_supports_it(self):
        contract = copy.deepcopy(self.contract)
        second = copy.deepcopy(contract["providers"][0]["maps"][0])
        second.update({"id": 2, "name": "other", "symbol": "other_state"})
        contract["providers"][0]["maps"].append(second)
        contract["providers"][0]["budgets"]["max_maps"] = 2
        contract["providers"][0]["budgets"]["max_map_bytes"] *= 2
        self.assert_invalid(contract, "exactly one map")

    def test_rejects_state_or_pointer_assembly_leaf(self):
        contract = copy.deepcopy(self.contract)
        leaf = self.leaf()
        leaf["inputs"][0]["type"] = {
            "kind": "handle",
            "resource": "file",
            "mode": "borrow",
        }
        contract["providers"][0]["assembly_leaves"].append(leaf)
        self.assert_invalid(contract, "pure scalar values only")

    def test_rejects_effectful_assembly_leaf(self):
        contract = copy.deepcopy(self.contract)
        contract["providers"][0]["assembly_leaves"].append(
            self.leaf(effects=["state.read"])
        )
        self.assert_invalid(contract, "must be pure and effect-free")

    def test_rejects_duplicate_method_id(self):
        contract = copy.deepcopy(self.contract)
        duplicate = copy.deepcopy(contract["methods"][0])
        duplicate["name"] = "other-read"
        contract["methods"].append(duplicate)
        self.assert_invalid(contract, "duplicate id")

    def test_rejects_nondeterministic_metadata(self):
        contract = copy.deepcopy(self.contract)
        contract["build_timestamp"] = "now"
        self.assert_invalid(contract, "nondeterministic metadata")

    def test_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "duplicate.json"
            path.write_text('{"format_version":1,"format_version":1}\n', encoding="utf-8")
            with self.assertRaisesRegex(component_gen.ContractError, "duplicate JSON key"):
                component_gen.load_contract(path)


class RuntimeAdmissionPackageTests(unittest.TestCase):
    def setUp(self):
        self.contract = component_gen.load_contract(SPEC)
        self.compiler_policy = component_gen.load_contract(POLICY)
        self.production = component_gen.load_contract(RUNTIME_PRODUCTION_POLICY)
        self.fault_test = component_gen.load_contract(RUNTIME_FAULT_TEST_POLICY)

    def validate_runtime(self, policy, digest):
        return component_gen.validate_runtime_admission_policy(
            policy,
            digest,
            self.contract,
            self.compiler_policy,
            TRUSTED_POLICY_HASH,
        )

    def test_kernel_policy_identity_constants_match_runtime_contract(self):
        source = (ROOT / "kernel" / "kernel" / "ebpfos" / "admission.c").read_text(
            encoding="utf-8"
        )

        def kernel_digest(name):
            match = re.search(
                rf"static const u8 {name}\[SHA256_DIGEST_SIZE\] = \{{(.*?)\}};",
                source,
                re.DOTALL,
            )
            self.assertIsNotNone(match, name)
            value = bytes(
                int(byte, 16)
                for byte in re.findall(r"0x([0-9a-fA-F]{2})", match.group(1))
            )
            self.assertEqual(len(value), 32, name)
            return value

        native = self.fault_test["native_bootstrap"]
        expected = {
            "ebpfos_kernel_abi_sha256": self.fault_test["kernel_abi_sha256"],
            "ebpfos_native_contract_sha256": native["contract_sha256"],
            "ebpfos_native_interface_sha256": native["interface_sha256"],
            "ebpfos_native_schema_sha256": native["schema_sha256"],
            "ebpfos_native_authority_sha256": native["authority_sha256"],
        }
        for name, digest in expected.items():
            self.assertEqual(
                kernel_digest(name),
                admission_wire.digest_bytes(digest, name),
                name,
            )

    @staticmethod
    def descriptor_fields():
        digest = b"d" * 32
        return {
            "flags": 0,
            "domain": admission_wire.DOMAIN_FILE,
            "use": admission_wire.USE_PRODUCTION_V1,
            "code_format": admission_wire.CODE_FORMAT_BPF_ELF,
            "verifier_profile": admission_wire.VERIFIER_PROFILE_FILE_PROVIDER,
            "realm_id": b"r" * 16,
            "policy_generation": 1,
            "policy_record_digest": digest,
            "host_policy_sha256": digest,
            "component_id": b"c" * 16,
            "component_version": 1,
            "provider_type_id": 1,
            "transition_id": 1,
            "predecessor_policy_generation": 1,
            "predecessor_policy_digest": digest,
            "predecessor_content_digest": digest,
            "contract_sha256": digest,
            "interface_sha256": digest,
            "authority_sha256": digest,
            "abstract_schema_sha256": digest,
            "concrete_schema_sha256": digest,
            "attested_elf_sha256": digest,
            "load_image_sha256": digest,
            "initial_map_sha256": digest,
            "abi_id": 1,
            "abi_version": 1,
            "context_size": 1152,
            "runtime_schema_u64": 1,
            "capability_mask": 7,
            "effect_mask": 63,
            "prog_type": admission_wire.BPF_PROG_TYPE_SYSCALL,
            "semantic_prog_flags": admission_wire.FILE_PROVIDER_SEMANTIC_FLAGS,
            "exact_insn_count": 1,
            "max_verified_insns": 1000000,
            "max_stack_depth": 512,
            "max_ctx_offset": 1152,
            "max_tail_calls": 0,
            "max_call_bytes": 1024,
            "resource": {
                "kind": admission_wire.RESOURCE_KIND_ARRAY_MAP,
                "flags": 7,
                "map_type": 2,
                "key_size": 4,
                "value_size": 256,
                "max_entries": 2,
                "map_flags": 0,
                "map_extra": 0,
                "logical_bytes": 520,
                "canonical_bytes": 512,
            },
        }

    def test_kernel_parity_load_image_digests_and_relocation_transform(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = pathlib.Path(temporary) / "work"
            _, audits, objects, _ = component_gen._perform_admission(
                self.contract,
                self.compiler_policy,
                TRUSTED_POLICY_HASH,
                ROOT,
                work,
            )
            expected = {
                "file-v1": "sha256:33cd829c6aebfbc08f49e644e719ac7846288af47d2e0afb2b019ad980dcad8e",
                "file-v2": "sha256:35519e526934c08088007184cd4f2e1566ec6c9bb3d0c4868faf35900de53837",
                "file-split-v2": "sha256:ec66eacf91c52f4572cd264866dacd38d9b2826c27de06967df7dad2a5d2fc0b",
            }
            self.assertEqual(
                {name: audit["load_image_sha256"] for name, audit in audits.items()},
                expected,
            )
            provider = self.compiler_policy["providers"][0]
            parsed = elf_audit.parse_elf(objects["file-v1"])
            section = parsed["section_by_name"][provider["contract"]["program"]["section"]]
            relocation = next(
                item
                for item in parsed["relocations"]
                if item["target_index"] == section["index"]
            )
            image = elf_audit.normalized_load_image(
                parsed, section, relocation["offset"]
            )
            first = struct.unpack_from("<BBhi", image, relocation["offset"])
            second = struct.unpack_from("<BBhi", image, relocation["offset"] + 8)
            self.assertEqual(first, (0x18, 0x11, 0, 0))
            self.assertEqual(second, (0, 0, 0, 0))

            mutant = dict(parsed)
            data = bytearray(parsed["data"])
            data[section["offset"] + relocation["offset"] + 1] = 0x21
            mutant["data"] = bytes(data)
            with self.assertRaisesRegex(
                elf_audit.ElfAuditError, "canonical BPF ldimm64"
            ):
                elf_audit.normalized_load_image(
                    mutant, section, relocation["offset"]
                )

    def test_fixed_little_endian_wire_sizes_offsets_domains_and_reserved_zero(self):
        policy_fields = {
            "flags": 3,
            "domain_mask": 2,
            "realm_id": b"r" * 16,
            "generation": 0x0102030405060708,
            "previous_record_digest": b"p" * 32,
            "host_policy_sha256": b"h" * 32,
            "verifier_profile_mask": 2,
            "capability_ceiling": 7,
            "effect_ceiling": 63,
            "max_static_insns": 4096,
            "max_verified_insns": 1000000,
            "max_stack_depth": 512,
            "max_context_size": 1152,
            "max_resources": 1,
            "max_map_bytes": 34736200,
            "max_call_bytes": 1024,
            "kernel_abi_sha256": b"k" * 32,
            "native_bootstrap_sha256": b"n" * 32,
        }
        record = admission_wire.pack_policy_record(policy_fields)
        descriptor = admission_wire.pack_component_descriptor(
            self.descriptor_fields()
        )
        self.assertEqual(len(record), 256)
        self.assertEqual(len(descriptor), 1024)
        self.assertEqual(record[:8], b"EBPFPOL1")
        self.assertEqual(descriptor[:8], b"EBPFDES1")
        self.assertEqual(struct.unpack_from("<Q", record, 40)[0], 0x0102030405060708)
        self.assertEqual(record[156:160], b"\0" * 4)
        self.assertEqual(record[240:256], b"\0" * 16)
        self.assertEqual(descriptor[672:], b"\0" * 352)
        self.assertTrue(
            admission_wire.policy_signing_payload(record).startswith(
                b"eBPFOS-policy-v1\0"
            )
        )
        self.assertTrue(
            admission_wire.admission_signing_payload(descriptor).startswith(
                b"eBPFOS-admission-v1\0"
            )
        )
        self.assertNotEqual(
            admission_wire.content_digest(descriptor),
            admission_wire.sha256(
                admission_wire.admission_signing_payload(descriptor)
            ),
        )
        mutated = bytearray(descriptor)
        mutated[672] = 1
        with self.assertRaisesRegex(admission_wire.WireError, "reserved"):
            admission_wire.validate_component_descriptor(mutated)

    def test_generated_c_and_python_wire_offsets_are_identical(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            header = root / "ebpfos-admission-v1.h"
            source = root / "parity.c"
            output = root / "parity.o"
            header.write_text(admission_wire.render_c_header(), encoding="ascii")
            source.write_text(
                '#include "ebpfos-admission-v1.h"\nint main(void) { return 0; }\n',
                encoding="ascii",
            )
            result = subprocess.run(
                [
                    "cc",
                    "-std=c11",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-c",
                    str(source),
                    "-o",
                    str(output),
                ],
                cwd=root,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_canonical_array_images_match_kernel_hash_golden_values(self):
        e3_config = bytes.fromhex(
            "4246534f4346473301000000000000000100000000000000"
        )
        cases = [
            ("v1", 256, 131073, [], 33554688, component_gen.PACKAGE_INITIAL_MAP_HASHES["production-v1"]),
            ("v2", 1056, 32770, [], 34605120, component_gen.PACKAGE_INITIAL_MAP_HASHES["production-v2"]),
            ("split-v2", 2080, 16386, [], 34082880, component_gen.PACKAGE_INITIAL_MAP_HASHES["split-v2-reader"]),
            (
                "e3",
                1056,
                32770,
                [{"key": 32769, "offset": 0, "data": e3_config}],
                34605120,
                component_gen.PACKAGE_INITIAL_MAP_HASHES["recovery-e3-fault"],
            ),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            for name, value_size, entries, writes, size, expected_hash in cases:
                with self.subTest(name=name):
                    path = root / f"{name}.img"
                    result = admission_wire.write_array_image(
                        path, value_size, entries, writes
                    )
                    self.assertEqual(result["canonical_bytes"], size)
                    self.assertEqual(result["sha256"], expected_hash)
                    self.assertEqual(path.stat().st_size, size)
            with (root / "e3.img").open("rb") as image:
                image.seek(32769 * 1056)
                self.assertEqual(image.read(24), e3_config)
                self.assertEqual(image.read(1056 - 24), b"\0" * (1056 - 24))

            with self.assertRaisesRegex(admission_wire.WireError, "overlap"):
                admission_wire.write_array_image(
                    root / "overlap.img",
                    8,
                    1,
                    [
                        {"key": 0, "offset": 0, "data": b"aa"},
                        {"key": 0, "offset": 1, "data": b"bb"},
                    ],
                )

    def test_runtime_policy_external_pins_and_typed_semantics(self):
        self.assertEqual(
            component_gen.content_hash(self.production),
            TRUSTED_RUNTIME_PRODUCTION_HASH,
        )
        self.assertEqual(
            component_gen.content_hash(self.fault_test),
            TRUSTED_RUNTIME_FAULT_TEST_HASH,
        )
        self.assertEqual(
            self.validate_runtime(self.production, TRUSTED_RUNTIME_PRODUCTION_HASH),
            TRUSTED_RUNTIME_PRODUCTION_HASH,
        )
        self.assertEqual(
            self.validate_runtime(self.fault_test, TRUSTED_RUNTIME_FAULT_TEST_HASH),
            TRUSTED_RUNTIME_FAULT_TEST_HASH,
        )
        with self.assertRaisesRegex(component_gen.ContractError, "external policy hash"):
            self.validate_runtime(self.production, "sha256:" + "0" * 64)

    def test_runtime_policy_rejects_semantic_authority_and_dag_mutants(self):
        cases = []

        capability = copy.deepcopy(self.production)
        capability["registries"]["capabilities"][0]["effects"].append("map.update")
        cases.append((capability, "effect semantics drift"))

        effect_bit = copy.deepcopy(self.production)
        effect_bit["registries"]["effects"][0]["bit"] = 6
        cases.append((effect_bit, "effect id/bit"))

        amplified = copy.deepcopy(self.production)
        amplified["descriptors"][0]["effects"].append("dma")
        cases.append((amplified, "fixed typed registry"))

        cycle = copy.deepcopy(self.production)
        cycle["descriptors"][0]["predecessor"] = {
            "kind": "descriptor",
            "descriptor": "production-v2",
        }
        cases.append((cycle, "cycle"))

        future = copy.deepcopy(self.fault_test)
        future["descriptors"][0]["policy_generation"] = 2
        future["descriptors"][1]["policy_generation"] = 1
        cases.append((future, "future policy generation"))

        forensic = copy.deepcopy(self.fault_test)
        forensic["descriptors"][1]["map_init"]["writes"][0]["data_hex"] = (
            "00" * 24
        )
        cases.append((forensic, "exact forensic"))

        production_fault = copy.deepcopy(self.production)
        production_fault["artifacts"].append(
            copy.deepcopy(self.fault_test["artifacts"][1])
        )
        cases.append((production_fault, "forbidden outside the fault-test realm"))

        unused_artifact = copy.deepcopy(self.fault_test)
        unused_artifact["artifacts"].append(
            {"id": "unused-v1", "kind": "compiler-provider", "provider": "file-v1"}
        )
        cases.append((unused_artifact, "exact fault-test artifact inventory"))

        swapped_artifacts = copy.deepcopy(self.fault_test)
        swapped_artifacts["descriptors"][0]["artifact"] = "recovery-e4"
        swapped_artifacts["descriptors"][2]["artifact"] = "recovery-e2"
        cases.append((swapped_artifacts, "artifact ID.*fixed use"))

        reader_amplified = copy.deepcopy(self.fault_test)
        next(
            item
            for item in reader_amplified["descriptors"]
            if item["id"] == "split-reader"
        )["capabilities"].append("file.append")
        cases.append((reader_amplified, "fixed use authority"))

        split_predecessor = copy.deepcopy(self.fault_test)
        next(
            item
            for item in split_predecessor["descriptors"]
            if item["id"] == "split-writer"
        )["predecessor"]["descriptor"] = "recovery-e3-fault"
        cases.append((split_predecessor, "split pair must share"))

        split_transition = copy.deepcopy(self.fault_test)
        next(
            item
            for item in split_transition["descriptors"]
            if item["id"] == "split-writer"
        )["transition_id"] += 2
        cases.append((split_transition, "split pair must share"))

        unrelated_duplicate = copy.deepcopy(self.fault_test)
        unrelated_duplicate["descriptors"][0]["transition_id"] = 259
        cases.append((unrelated_duplicate, "duplicated outside the split pair"))

        for mutant, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(
                component_gen.ContractError, message
            ):
                self.validate_runtime(mutant, component_gen.content_hash(mutant))

    def test_package_generation_is_deterministic_separated_and_unsigned(self):
        cases = [
            (
                "production",
                self.production,
                TRUSTED_RUNTIME_PRODUCTION_HASH,
                2,
                2,
                False,
            ),
            (
                "fault-test",
                self.fault_test,
                TRUSTED_RUNTIME_FAULT_TEST_HASH,
                7,
                3,
                True,
            ),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = pathlib.Path(temporary)
            for label, runtime_policy, digest, descriptors, images, has_fault in cases:
                with self.subTest(profile=label):
                    first = temporary_path / f"{label}-first"
                    second = temporary_path / f"{label}-second"
                    component_gen.generate_runtime_package(
                        self.contract,
                        self.compiler_policy,
                        TRUSTED_POLICY_HASH,
                        runtime_policy,
                        digest,
                        ROOT,
                        first,
                    )
                    component_gen.generate_runtime_package(
                        self.contract,
                        self.compiler_policy,
                        TRUSTED_POLICY_HASH,
                        runtime_policy,
                        digest,
                        ROOT,
                        second,
                    )
                    first_files = sorted(
                        path.relative_to(first)
                        for path in first.rglob("*")
                        if path.is_file()
                    )
                    second_files = sorted(
                        path.relative_to(second)
                        for path in second.rglob("*")
                        if path.is_file()
                    )
                    self.assertEqual(first_files, second_files)
                    for relative in first_files:
                        self.assertEqual(
                            elf_audit.sha256_file(first / relative),
                            elf_audit.sha256_file(second / relative),
                        )
                    manifest = json.loads(
                        (first / "package.manifest.json").read_text(encoding="utf-8")
                    )
                    load_check = json.loads(
                        (first / "package.load-check.json").read_text(encoding="utf-8")
                    )
                    signing = json.loads(
                        (first / "signing-request.json").read_text(encoding="utf-8")
                    )
                    self.assertEqual(len(manifest["descriptors"]), descriptors)
                    self.assertEqual(len(manifest["map_images"]), images)
                    self.assertEqual(manifest["test_only"], has_fault)
                    self.assertFalse(manifest["signing_complete"])
                    self.assertFalse(manifest["runtime_enrollment_complete"])
                    self.assertFalse(manifest["package_admissible"])
                    self.assertFalse(load_check["package_admissible"])
                    self.assertEqual(
                        load_check["production_test_separation"][
                            "fault_provider_present"
                        ],
                        has_fault,
                    )
                    self.assertFalse(signing["private_key_operations_permitted"])
                    self.assertEqual(
                        len(signing["requests"]),
                        len(manifest["policies"])
                        + descriptors
                        + len(runtime_policy.get("state_adapters", [])),
                    )
                    forbidden = [
                        path
                        for path in first.rglob("*")
                        if path.suffix in {".key", ".pem", ".p7s"}
                    ]
                    self.assertEqual(forbidden, [])
                    previous_policy_digest = b"\0" * 32
                    for policy in manifest["policies"]:
                        record = first / policy["record"]["file"]
                        payload = first / policy["signing_payload"]["file"]
                        record_bytes = record.read_bytes()
                        self.assertEqual(record.stat().st_size, 256)
                        self.assertEqual(
                            payload.read_bytes(),
                            b"eBPFOS-policy-v1\0" + record_bytes,
                        )
                        self.assertEqual(
                            admission_wire.policy_record_digest(record_bytes),
                            policy["record_digest"],
                        )
                        self.assertEqual(record_bytes[48:80], previous_policy_digest)
                        self.assertEqual(
                            record_bytes[80:112],
                            admission_wire.digest_bytes(digest),
                        )
                        previous_policy_digest = admission_wire.digest_bytes(
                            policy["record_digest"]
                        )
                    for descriptor in manifest["descriptors"]:
                        record = first / descriptor["descriptor"]["file"]
                        payload = first / descriptor["signing_payload"]["file"]
                        descriptor_bytes = record.read_bytes()
                        self.assertEqual(record.stat().st_size, 1024)
                        self.assertEqual(
                            payload.read_bytes(),
                            b"eBPFOS-admission-v1\0" + descriptor_bytes,
                        )
                        self.assertEqual(
                            admission_wire.content_digest(descriptor_bytes),
                            descriptor["content_digest"],
                        )
                        self.assertEqual(
                            descriptor_bytes[432:464],
                            admission_wire.digest_bytes(
                                descriptor["load_image_sha256"]
                            ),
                        )
                        self.assertEqual(
                            descriptor_bytes[464:496],
                            admission_wire.digest_bytes(
                                descriptor["initial_map_sha256"]
                            ),
                        )
                        self.assertEqual(
                            descriptor["load_image_sha256"],
                            next(
                                artifact["elf_audit"]["load_image_sha256"]
                                for artifact in manifest["artifacts"]
                                if artifact["id"] == descriptor["artifact"]
                            ),
                        )
                    if has_fault:
                        adapter_request = next(
                            item
                            for item in signing["requests"]
                            if item["kind"] == "state-adapter"
                        )
                        adapter_record_path = first / adapter_request["record"]["file"]
                        adapter_payload_path = first / adapter_request["payload"]["file"]
                        adapter_bytes = adapter_record_path.read_bytes()
                        admission_wire.validate_state_adapter_record(adapter_bytes)
                        self.assertEqual(
                            len(adapter_bytes), admission_wire.STATE_ADAPTER_RECORD_SIZE
                        )
                        self.assertEqual(adapter_bytes[:8], b"EBPFADP1")
                        self.assertEqual(adapter_bytes[120:136], b"split-v1-to-v2\0\0")
                        self.assertEqual(
                            int.from_bytes(adapter_bytes[144:152], "little"),
                            0xEEE4A07CB179AEE4,
                        )
                        self.assertEqual(
                            int.from_bytes(adapter_bytes[216:224], "little"),
                            0x303244DEB5C78866,
                        )
                        self.assertEqual(
                            int.from_bytes(adapter_bytes[416:424], "little"), 4
                        )
                        manifest_adapter = manifest["state_adapters"][0]
                        self.assertEqual(manifest_adapter["id"], "split-v1-to-v2")
                        self.assertNotEqual(
                            adapter_bytes[152:184],
                            adapter_bytes[264:296],
                        )
                        self.assertNotEqual(
                            adapter_bytes[184:216],
                            adapter_bytes[360:392],
                        )
                        self.assertEqual(
                            adapter_payload_path.read_bytes(),
                            admission_wire.state_adapter_signing_payload(adapter_bytes),
                        )
                        self.assertEqual(
                            adapter_request["content_digest"],
                            admission_wire.state_adapter_content_digest(adapter_bytes),
                        )

    def test_adapter_mutants_fail_before_map_image_materialization(self):
        cases = []
        bad_digest = copy.deepcopy(self.fault_test)
        bad_digest["state_adapters"][0]["program_sha256"] = "sha256:" + "0" * 64
        cases.append((bad_digest, "adapter program digest mismatch"))

        wrong_schema = copy.deepcopy(self.fault_test)
        wrong_schema["state_adapters"][0]["target"]["runtime_schema_hash"] = (
            "0x1111111111111111"
        )
        cases.append((wrong_schema, "pinned split-v2 runtime schema"))

        amplified_target = copy.deepcopy(self.fault_test)
        amplified_target["state_adapters"][0]["target"]["roles"][0][
            "capability_mask"
        ] = 7
        cases.append((amplified_target, "target reader capability mask is not exact"))

        for index, (mutant, message) in enumerate(cases):
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temporary:
                output = pathlib.Path(temporary) / f"mutant-{index}"
                with mock.patch.object(
                    component_gen, "_materialize_map_images"
                ) as materialize_maps, self.assertRaisesRegex(
                    component_gen.ContractError, message
                ):
                    component_gen.generate_runtime_package(
                        self.contract,
                        self.compiler_policy,
                        TRUSTED_POLICY_HASH,
                        mutant,
                        component_gen.content_hash(mutant),
                        ROOT,
                        output,
                    )
                materialize_maps.assert_not_called()
                self.assertFalse(os.path.lexists(output))

    def test_package_failure_publishes_no_artifact(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = pathlib.Path(temporary)
            output = parent / "result"
            with self.assertRaisesRegex(component_gen.ContractError, "external policy hash"):
                component_gen.generate_runtime_package(
                    self.contract,
                    self.compiler_policy,
                    TRUSTED_POLICY_HASH,
                    self.production,
                    "sha256:" + "0" * 64,
                    ROOT,
                    output,
                )
            self.assertFalse(os.path.lexists(output))
            self.assertEqual(list(parent.glob(".result.stage-*")), [])

    def test_fault_artifact_digest_failure_publishes_no_package(self):
        mutant = copy.deepcopy(self.fault_test)
        mutant["artifacts"][1]["expected_elf_sha256"] = "sha256:" + "0" * 64
        mutant_digest = component_gen.content_hash(mutant)
        with tempfile.TemporaryDirectory() as temporary:
            parent = pathlib.Path(temporary)
            output = parent / "result"
            with self.assertRaisesRegex(
                component_gen.ContractError, "fault-test ELF digest mismatch"
            ):
                component_gen.generate_runtime_package(
                    self.contract,
                    self.compiler_policy,
                    TRUSTED_POLICY_HASH,
                    mutant,
                    mutant_digest,
                    ROOT,
                    output,
                )
            self.assertFalse(os.path.lexists(output))
            self.assertEqual(list(parent.glob(".result.stage-*")), [])


if __name__ == "__main__":
    unittest.main()
