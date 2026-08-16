#!/usr/bin/env python3

import copy
import importlib.util
import json
import os
import pathlib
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
TRUSTED_POLICY_HASH = "sha256:e3b89623146b7ddc1468a31148d37c90d93b60aa470e8cd82f1959a06df30be9"

sys.path.insert(0, str(TOOL_DIR))
module_spec = importlib.util.spec_from_file_location("ebpfos_component_gen", TOOL)
component_gen = importlib.util.module_from_spec(module_spec)
assert module_spec.loader is not None
module_spec.loader.exec_module(component_gen)
import elf_audit  # noqa: E402  (loaded from TOOL_DIR above)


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
            self.assertEqual(len(first_files), 5)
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


if __name__ == "__main__":
    unittest.main()
