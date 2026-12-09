from pathlib import Path
import re

import streamlit as st


def parse_rules_md(md_text: str) -> tuple[str, list[dict]]:
    header = "# BRAND & FMCG Compliance Ruleset (v1.0)"
    rows = []
    pattern = re.compile(r"^- \*\*(RULE-\d+)\s*(?:\(([^)]+)\))?:\*\*\s*(.+)$")
    for line in md_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            header = stripped
            continue
        match = pattern.match(stripped)
        if match:
            rows.append(
                {
                    "Rule ID": match.group(1),
                    "Category": match.group(2) or "",
                    "Compliance Rule": match.group(3),
                }
            )
    return header, rows


def serialize_rules_md(header: str, rows: list[dict]) -> str:
    lines = [header.strip(), ""]
    for row in rows:
        rid = str(row.get("Rule ID") or "").strip()
        cat = str(row.get("Category") or "").strip()
        desc = str(row.get("Compliance Rule") or "").strip()
        if not rid or not desc:
            continue
        if cat:
            lines.append(f"- **{rid} ({cat}):** {desc}")
        else:
            lines.append(f"- **{rid}:** {desc}")
    return "\n".join(lines) + "\n"


def render_rulebook_editor(rules_file: Path) -> None:
    st.subheader("Brand & Regulatory Rulebook Editor")
    st.caption(
        "Edit any rule inside its input boxes below and click Save. Python formats everything cleanly "
        "into fmcg_claims_rules.md for the FAISS retriever."
    )

    if not rules_file.exists():
        st.error(f"Rulebook not found at {rules_file}")
        return

    raw_md = rules_file.read_text(encoding="utf-8")
    header_line, rule_rows = parse_rules_md(raw_md)

    top_left, top_right = st.columns([1, 2])
    with top_left:
        st.metric("Active Indexed Rules", len(rule_rows))
    with top_right:
        st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
        save_top = st.button("💾 Save All Rule Changes", type="primary", use_container_width=True)

    updated_rows = []
    for idx, row in enumerate(rule_rows):
        uid = f"{idx}_{row['Rule ID']}"
        with st.container(border=True):
            c1, c2, c3 = st.columns([1.1, 2.4, 0.5])
            rid_val = c1.text_input("Rule ID", value=row["Rule ID"], key=f"rid_{uid}")
            cat_val = c2.text_input(
                "Category",
                value=row["Category"],
                placeholder="e.g., No Medical Claims",
                key=f"cat_{uid}",
            )
            c3.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if c3.button("🗑️", key=f"del_{uid}", help=f"Delete {row['Rule ID']}", use_container_width=True):
                remaining = [r for i, r in enumerate(rule_rows) if i != idx]
                rules_file.write_text(serialize_rules_md(header_line, remaining), encoding="utf-8")
                st.rerun()

            desc_val = st.text_area(
                "Compliance Requirement",
                value=row["Compliance Rule"],
                height=72,
                key=f"desc_{uid}",
            )
            updated_rows.append(
                {
                    "Rule ID": rid_val,
                    "Category": cat_val,
                    "Compliance Rule": desc_val,
                }
            )

    if save_top:
        rules_file.write_text(serialize_rules_md(header_line, updated_rows), encoding="utf-8")
        st.success("Saved all rule updates to fmcg_claims_rules.md!")

    st.divider()
    st.markdown("#### ➕ Add a New Compliance Rule")
    with st.container(border=True):
        next_num = len(rule_rows) + 1
        with st.form("add_new_rule_box", clear_on_submit=True):
            ac1, ac2 = st.columns([1.1, 2.9])
            new_id = ac1.text_input("New Rule ID", value=f"RULE-{next_num:02d}")
            new_cat = ac2.text_input("Category", placeholder="e.g., Caffeine & Serving Disclosure")
            new_desc = st.text_area(
                "Compliance Requirement",
                placeholder="Write the exact rule the Critic agent must enforce...",
                height=75,
            )
            if st.form_submit_button("➕ Add Rule to Rulebook", type="primary"):
                if new_id.strip() and new_desc.strip():
                    updated_rows.append(
                        {
                            "Rule ID": new_id.strip().upper(),
                            "Category": new_cat.strip(),
                            "Compliance Rule": new_desc.strip(),
                        }
                    )
                    rules_file.write_text(serialize_rules_md(header_line, updated_rows), encoding="utf-8")
                    st.success(f"Added {new_id.strip().upper()}!")
                    st.rerun()
                else:
                    st.warning("Please enter both a Rule ID and a Compliance Requirement.")

    with st.expander("Preview Generated Markdown (FAISS Input)"):
        st.code(rules_file.read_text(encoding="utf-8"), language="markdown")