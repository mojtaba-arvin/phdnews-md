#!/usr/bin/env python3
"""Deterministic parser for the pinned Gatsby GraphQL template snapshot."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


class GraphQLSyntaxError(ValueError):
    pass


def lex(text: str) -> list[dict[str, Any]]:
    tokens = []
    i = 0
    line = 1
    col = 1
    punctuation = set("!$():=@[]{|}&")

    def take() -> str:
        nonlocal i, line, col
        c = text[i]
        i += 1
        if c == "\n":
            line, col = line + 1, 1
        else:
            col += 1
        return c

    while i < len(text):
        c = text[i]
        if c.isspace() or c == ",":
            take()
            continue
        if c == "#":
            while i < len(text) and text[i] != "\n":
                take()
            continue
        offset, start_line, start_col = i, line, col
        if text.startswith('"""', i):
            take(); take(); take()
            value = ""
            while i < len(text) and not text.startswith('"""', i):
                if text.startswith('\\"""', i):
                    take(); take(); take(); take()
                    value += '"""'
                else:
                    value += take()
            if i == len(text):
                raise GraphQLSyntaxError(f"Unclosed block string at {start_line}:{start_col}")
            take(); take(); take()
            tokens.append({"k":"BLOCK_STRING","v":value,"loc":[offset,start_line,start_col]})
            continue
        if c == '"':
            value = take()
            escaped = False
            while i < len(text):
                x = take()
                value += x
                if escaped:
                    escaped = False
                elif x == "\\":
                    escaped = True
                elif x == '"':
                    break
            else:
                raise GraphQLSyntaxError(f"Unclosed string at {start_line}:{start_col}")
            tokens.append({"k":"STRING","v":value,"loc":[offset,start_line,start_col]})
            continue
        if text.startswith("...", i):
            take(); take(); take()
            tokens.append({"k":"PUNCT","v":"...","loc":[offset,start_line,start_col]})
            continue
        if c in punctuation:
            take()
            tokens.append({"k":"PUNCT","v":c,"loc":[offset,start_line,start_col]})
            continue
        if c.isalpha() or c == "_":
            value = take()
            while i < len(text) and (text[i].isalnum() or text[i] == "_"):
                value += take()
            tokens.append({"k":"NAME","v":value,"loc":[offset,start_line,start_col]})
            continue
        if c == "-" or c.isdigit():
            value = take()
            while i < len(text) and (text[i].isalnum() or text[i] in ".+-"):
                value += take()
            tokens.append({"k":"NUMBER","v":value,"loc":[offset,start_line,start_col]})
            continue
        raise GraphQLSyntaxError(f"Unexpected {c!r} at {line}:{col}")
    tokens.append({"k":"EOF","v":"","loc":[len(text),line,col]})
    return tokens


class Parser:
    def __init__(self, text: str):
        self.t = lex(text)
        self.i = 0

    def peek(self):
        return self.t[self.i]

    def accept(self, value):
        if self.peek()["v"] == value:
            token = self.peek()
            self.i += 1
            return token
        return None

    def take(self, value=None):
        token = self.peek()
        if value is not None and token["v"] != value:
            raise GraphQLSyntaxError(f"Expected {value!r}, got {token['v']!r} at {token['loc'][1]}:{token['loc'][2]}")
        self.i += 1
        return token

    def name(self):
        token = self.peek()
        if token["k"] != "NAME":
            raise GraphQLSyntaxError(f"Expected name at {token['loc'][1]}:{token['loc'][2]}")
        self.i += 1
        return token

    def document(self):
        out = []
        while self.peek()["k"] != "EOF":
            if self.peek()["v"] == "{":
                loc = self.peek()["loc"]
                out.append({"kind":"operation","operation":"query","name":None,"variables":[],"directives":[],"selections":self.selection_set(),"loc":loc})
            elif self.peek()["v"] == "fragment":
                out.append(self.fragment())
            elif self.peek()["v"] in ("query","mutation","subscription"):
                out.append(self.operation())
            else:
                raise GraphQLSyntaxError(f"Unexpected definition {self.peek()['v']!r}")
        return out

    def operation(self):
        token = self.take()
        name = self.name()["v"] if self.peek()["k"] == "NAME" else None
        variables = self.variables() if self.peek()["v"] == "(" else []
        directives = self.directives()
        return {"kind":"operation","operation":token["v"],"name":name,"variables":variables,"directives":directives,"selections":self.selection_set(),"loc":token["loc"]}

    def fragment(self):
        token = self.take("fragment")
        name = self.name()["v"]
        self.take("on")
        condition = self.name()["v"]
        return {"kind":"fragment","name":name,"type_condition":condition,"directives":self.directives(),"selections":self.selection_set(),"loc":token["loc"]}

    def variables(self):
        out = []
        self.take("(")
        while self.peek()["v"] != ")":
            token = self.take("$")
            name = self.name()["v"]
            self.take(":")
            type_ref = self.type_ref()
            default = self.value() if self.accept("=") else None
            out.append({"name":name,"type":type_ref,"default":default,"directives":self.directives(),"loc":token["loc"]})
        self.take(")")
        return out

    def type_ref(self):
        if self.accept("["):
            value = "[" + self.type_ref()
            self.take("]")
            value += "]"
        else:
            value = self.name()["v"]
        if self.accept("!"):
            value += "!"
        return value

    def args(self):
        out = []
        if not self.accept("("):
            return out
        while self.peek()["v"] != ")":
            key = self.name()
            self.take(":")
            out.append({"name":key["v"],"value":self.value(),"loc":key["loc"]})
        self.take(")")
        return out

    def value(self):
        token = self.peek()
        if self.accept("$"):
            return {"variable":self.name()["v"]}
        if self.accept("["):
            values = []
            while self.peek()["v"] != "]":
                values.append(self.value())
            self.take("]")
            return values
        if self.accept("{"):
            values = {}
            while self.peek()["v"] != "}":
                key = self.name()["v"]
                if key in values:
                    raise GraphQLSyntaxError(f"Duplicate input key {key}")
                self.take(":")
                values[key] = self.value()
            self.take("}")
            return values
        if token["k"] in ("STRING","BLOCK_STRING","NUMBER"):
            self.take()
            return {"kind":token["k"].lower(),"value":token["v"]}
        if token["k"] == "NAME":
            self.take()
            if token["v"] == "true": return True
            if token["v"] == "false": return False
            if token["v"] == "null": return None
            return {"enum":token["v"]}
        raise GraphQLSyntaxError(f"Invalid value {token['v']!r}")

    def directives(self):
        out = []
        while self.accept("@"):
            token = self.t[self.i - 1]
            out.append({"name":self.name()["v"],"arguments":self.args(),"loc":token["loc"]})
        return out

    def selection_set(self):
        self.take("{")
        out = []
        while self.peek()["v"] != "}":
            if self.peek()["k"] == "EOF":
                raise GraphQLSyntaxError("Unclosed selection set")
            out.append(self.selection())
        self.take("}")
        return out

    def selection(self):
        if self.accept("..."):
            token = self.t[self.i - 1]
            if self.accept("on"):
                condition = self.name()["v"]
                return {"kind":"inline","condition":condition,"directives":self.directives(),"selections":self.selection_set(),"loc":token["loc"]}
            if self.peek()["v"] in ("@","{"):
                return {"kind":"inline","condition":None,"directives":self.directives(),"selections":self.selection_set(),"loc":token["loc"]}
            return {"kind":"spread","name":self.name()["v"],"directives":self.directives(),"loc":token["loc"]}
        token = self.name()
        alias, name = None, token["v"]
        if self.accept(":"):
            alias, name = name, self.name()["v"]
        arguments = self.args()
        directives = self.directives()
        children = self.selection_set() if self.peek()["v"] == "{" else []
        return {"kind":"field","name":name,"alias":alias,"arguments":arguments,"directives":directives,"selections":children,"loc":token["loc"]}


def extract_query(source: str) -> str:
    match = re.search(r"\bgraphql\s*[\x60]", source)
    if not match:
        raise GraphQLSyntaxError("No graphql tagged template")
    start = match.end()
    i, escaped = start, False
    while i < len(source):
        c = source[i]
        if escaped:
            escaped = False
        elif c == "\\":
            escaped = True
        elif c == chr(96):
            body = source[start:i]
            if chr(36) + "{" in body:
                raise GraphQLSyntaxError("GraphQL template interpolation is not supported")
            return body
        i += 1
    raise GraphQLSyntaxError("Unterminated graphql tagged template")


def canonical(value: Any) -> str:
    def clean(item):
        if isinstance(item, dict):
            return {k:clean(v) for k,v in item.items() if k not in {"loc","source_file","source_blob_sha"}}
        if isinstance(item, list):
            return [clean(v) for v in item]
        return item
    return json.dumps(clean(value),ensure_ascii=False,sort_keys=False,separators=(",",":"))


def expand(operation, fragments, conflicts, operation_file, operation_blob):
    fields, unresolved = [], []

    def walk(selections, response, source, trace, conditions, stack, current_file, current_blob):
        for item in selections:
            if item["kind"] == "field":
                rp, sp = response + [item["alias"] or item["name"]], source + [item["name"]]
                fields.append({"response_path":".".join(rp),"source_field_path":".".join(sp),"field_name":item["name"],"alias":item["alias"],"arguments":item["arguments"],"directives":item["directives"],"type_conditions":conditions,"fragment_trace":trace,"source_location":item["loc"],"source_file":current_file,"source_blob_sha":current_blob})
                if item["selections"]:
                    walk(item["selections"],rp,sp,trace,conditions,stack,current_file,current_blob)
            elif item["kind"] == "inline":
                walk(item["selections"],response,source,trace,conditions+([item["condition"]] if item["condition"] else []),stack,current_file,current_blob)
            else:
                name = item["name"]
                if name in stack:
                    unresolved.append({"kind":"fragment_cycle","name":name,"stack":stack+[name],"source_location":item["loc"]})
                    continue
                if name in conflicts:
                    unresolved.append({"kind":"conflicting_fragment_definition","name":name,"source_location":item["loc"]})
                    continue
                fragment = fragments.get(name)
                if fragment is None:
                    unresolved.append({"kind":"unresolved_fragment","name":name,"source_location":item["loc"]})
                    continue
                trace2 = trace + [{"name":name,"spread_location":item["loc"],"spread_source_file":current_file,"definition_location":fragment["loc"],"definition_source_file":fragment["source_file"],"definition_blob_sha":fragment["source_blob_sha"],"directives":item["directives"]}]
                walk(fragment["selections"],response,source,trace2,conditions+[fragment["type_condition"]],stack+[name],fragment["source_file"],fragment["source_blob_sha"])

    walk(operation["selections"],[],[],[],[],[],operation_file,operation_blob)
    return fields, unresolved


def parse_snapshot(snapshot):
    source = snapshot.get("source",{})
    commit = snapshot.get("source_commit") or source.get("commit")
    files = snapshot.get("files")
    if not isinstance(files,list):
        raise ValueError("snapshot must contain a files array")
    docs, fragment_sites, op_count = [], {}, 0
    for item in files:
        path, content = item.get("path"), item.get("content")
        if not isinstance(path,str) or not isinstance(content,str):
            raise ValueError("snapshot file entries require path and content")
        definitions = Parser(extract_query(content)).document()
        operations = [d for d in definitions if d["kind"] == "operation"]
        op_count += len(operations)
        for frag in [d for d in definitions if d["kind"] == "fragment"]:
            fragment_sites.setdefault(frag["name"],[]).append({**frag,"source_file":path,"source_blob_sha":item.get("blob")})
        document_errors = []
        if len(operations) > 1:
            document_errors.append({"kind":"multiple_root_operations","operation_names":[op["name"] for op in operations]})
        docs.append({"source_file":path,"source_blob_sha":item.get("blob"),"operations":operations,"document_errors":document_errors})

    fragments, duplicates, conflicts = {}, [], set()
    for name, sites in fragment_sites.items():
        fragments[name] = sites[0]
        if len(sites) > 1:
            same = len({canonical(site) for site in sites}) == 1
            duplicates.append({"name":name,"definition_count":len(sites),"structurally_identical":same,"source_files":[s["source_file"] for s in sites],"source_blob_shas":[s["source_blob_sha"] for s in sites]})
            if not same:
                conflicts.add(name)

    expanded, paths, unresolved_count = [], set(), 0
    for doc in docs:
        ops = []
        for operation in doc["operations"]:
            fields, unresolved = expand(operation,fragments,conflicts,doc["source_file"],doc["source_blob_sha"])
            unresolved_count += len(unresolved)
            paths.update(f["response_path"] for f in fields)
            ops.append({"name":operation["name"],"operation":operation["operation"],"variables":operation["variables"],"directives":operation["directives"],"fields":fields,"unresolved_fragment_references":unresolved})
        expanded.append({"source_file":doc["source_file"],"source_blob_sha":doc["source_blob_sha"],"document_errors":doc["document_errors"],"operations":ops})

    return {
        "schema":"phdnews-graphql-selection-ir/v1",
        "source":{"repository":source.get("repository","p1458/phdnews"),"commit":commit,"root":source.get("root","gatsby-site/src/templates")},
        "summary":{"documents_parsed":len(docs),"operations_parsed":op_count,"documents_with_multiple_root_operations":sum(bool(doc["document_errors"]) for doc in docs),"unique_fragment_names":len(fragment_sites),"fragment_definition_sites":sum(len(x) for x in fragment_sites.values()),"duplicate_fragment_names":len(duplicates),"conflicting_duplicate_fragment_names":len(conflicts),"unresolved_fragment_references":unresolved_count,"unique_expanded_response_paths":len(paths)},
        "compiler_semantics":{
            "fragment_scope":"global_across_parsed_files",
            "identical_duplicate":"retain_first_registered_definition_and_ignore_later_identical_definition",
            "conflicting_duplicate":"report_conflict_and_remove_name_from_registry",
            "fragment_spreads":"resolve_recursive_global_fragment_closure",
            "cycle_handling":"report_cycle_without_infinite_recursion",
            "missing_fragment":"report_unresolved_reference",
            "root_operations_per_file":"at_most_one",
            "reference":"Gatsby 3.14.5 query compiler processQueries/extractOperations/processDefinitions"
        },
        "fragment_definitions":[
            {"name":name,"definitions":[
                {"source_file":site["source_file"],"source_blob_sha":site["source_blob_sha"],"source_location":site["loc"],"type_condition":site["type_condition"],"directives":site["directives"],"selections":site["selections"]}
                for site in sites
            ]}
            for name,sites in fragment_sites.items()
        ],
        "duplicate_fragment_definitions":duplicates,
        "documents":expanded,
    }


def run(snapshot_path: Path, output_path: Path, check: bool = False) -> int:
    result = parse_snapshot(json.loads(snapshot_path.read_text(encoding="utf-8")))
    text = json.dumps(result,ensure_ascii=False,indent=2) + "\n"
    if check:
        if not output_path.is_file() or output_path.read_text(encoding="utf-8") != text:
            print("GraphQL selection IR missing or stale",file=sys.stderr)
            return 1
        print(f"verified {result['summary']['documents_parsed']} documents and {result['summary']['unique_expanded_response_paths']} paths")
        return 0
    output_path.parent.mkdir(parents=True,exist_ok=True)
    output_path.write_text(text,encoding="utf-8",newline="\n")
    print(f"parsed {result['summary']['documents_parsed']} documents and {result['summary']['operations_parsed']} operations")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot",type=Path,default=Path("migration/snapshots/source/templates.json"))
    parser.add_argument("--output",type=Path,default=Path("migration/intermediate/graphql-template-selection-ir.json"))
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    return run(args.snapshot,args.output,args.check)


if __name__ == "__main__":
    raise SystemExit(main())
