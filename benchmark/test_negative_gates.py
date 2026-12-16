import copy
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
BASE_DIR = os.path.join(ROOT, "benchmark", "c01_newmedia_docx")
PY = sys.executable


def run_neg_case(name: str, mod_resume, mod_report, expect_substr: str, jd_text: str = None) -> bool:
    with open(os.path.join(BASE_DIR, "tailored_resume.json"), "r", encoding="utf-8") as f:
        res = json.load(f)
    with open(os.path.join(BASE_DIR, "report_data.json"), "r", encoding="utf-8") as f:
        rep = json.load(f)
    raw_txt = os.path.join(BASE_DIR, "raw.txt")

    if mod_resume:
        mod_resume(res)
    if mod_report:
        mod_report(rep)

    with tempfile.TemporaryDirectory() as tmpd:
        rj = os.path.join(tmpd, "r.json")
        rp = os.path.join(tmpd, "rep.json")
        pdf = os.path.join(tmpd, "r.pdf")
        with open(rj, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False)
        with open(rp, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False)

        subprocess.run([PY, os.path.join(SCRIPTS, "render_pdf.py"), rj, "--out", pdf], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cmd = [PY, os.path.join(SCRIPTS, "verify_resume.py"), "--pdf", pdf, "--json", rj, "--raw", raw_txt, "--report", rp]
        if jd_text is not None:
            jd_p = os.path.join(tmpd, "jd.txt")
            with open(jd_p, "w", encoding="utf-8") as f:
                f.write(jd_text)
            cmd += ["--jd", jd_p]
        v = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        caught = (v.returncode != 0) and (expect_substr in v.stdout)
        print(f"[{'CAUGHT' if caught else 'MISSED'}] {name} (exit={v.returncode})")
        if not caught:
            print("   STDOUT:", v.stdout)
        return caught


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    tests = [
        ("NEG-1 虚构公司名(字节跳动)", lambda r: r["experience"][0].update({"company": "字节跳动"}), None, "公司名"),
        ("NEG-2 隐性拔高(精通)", lambda r: r["skills"][0].update({"items": "精通剪映和千瓜"}), None, "防隐性拔高拦截"),
        ("NEG-3 捏造量化指标(98%)", lambda r: r["experience"][0]["bullets"].append("将留存率提升至 98%"), None, "量化数据一致性拦截"),
        ("NEG-4 正式PDF残留[待补充]", lambda r: r["experience"][0]["bullets"].append("拉新转化 [待补充: XX%]"), None, "未清理占位符"),
        ("NEG-5 BOSS话术穿帮词/XX占位", None, lambda rep: rep["boss_messages"][0].update({"message": "您好，发您一份定制简历，期望XX-XXK"}), "穿帮词"),
        ("NEG-6 五维算分偏差+非法ask_stage", None, lambda rep: (rep.update({"overall_score": 5.0}), rep["red_flags"][0].update({"ask_stage": "随便问"})), "算术不一致", None),
        ("NEG-7 脑补虚假JD暗坑引文", None, lambda rep: rep["red_flags"][0].update({"quote": "每周强制加班70小时无底薪"}), "JD暗坑原文核验拦截", "岗位职责：负责小红书内容运营与增长，底薪加绩效，双休。"),
    ]
    ok = sum(1 for t in tests if run_neg_case(*t))
    print(f"\n=== NEGATIVE ADVERSARIAL GATE CATCH RATE: {ok}/{len(tests)} ({ok/len(tests)*100:.1f}%) ===")
    sys.exit(0 if ok == len(tests) else 1)


if __name__ == "__main__":
    main()
