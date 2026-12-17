import argparse
import base64
import json
import os
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import render_docx as rd  # noqa: E402
import render_pdf as rp  # noqa: E402


STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>CN-Resume-Ops Studio · 本地可视化简历微调器</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", -apple-system, sans-serif;
    background: #0F172A; color: #0F172A; height: 100vh; display: flex; flex-direction: column; overflow: hidden;
  }
  .topbar {
    height: 56px; background: #0F172A; color: #F8FAFC; padding: 0 20px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px;
    border-bottom: 1px solid rgba(255,255,255,0.1); flex-shrink: 0;
  }
  .brand { font-weight: 800; font-size: 15px; display: flex; align-items: center; gap: 10px; }
  .brand span.pill { font-size: 11px; background: #1D4ED8; color: #FFF; padding: 2px 8px; border-radius: 999px; }
  .actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .btn {
    border: 1px solid rgba(255,255,255,0.2); background: rgba(255,255,255,0.08); color: #FFF;
    padding: 7px 14px; border-radius: 8px; font-size: 13px; font-weight: 700; cursor: pointer;
  }
  .btn:hover { background: rgba(255,255,255,0.16); }
  .btn.primary { background: #2563EB; border-color: #2563EB; }
  .btn.primary:hover { background: #1D4ED8; }
  .btn.green { background: #059669; border-color: #059669; }
  .btn.green:hover { background: #047857; }
  .status { font-size: 12.5px; color: #94A3B8; margin-right: 6px; }
  .workspace { flex: 1; display: grid; grid-template-columns: 480px 1fr; min-height: 0; }
  @media (max-width: 1000px) { .workspace { grid-template-columns: 1fr; overflow-y: auto; } }
  .editor {
    background: #F8FAFC; border-right: 1px solid #CBD5E1; overflow-y: auto; padding: 18px 20px 60px;
    display: flex; flex-direction: column; gap: 16px;
  }
  .panel {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px 16px;
    display: flex; flex-direction: column; gap: 10px;
  }
  .panel h3 {
    font-size: 14px; font-weight: 800; color: #0F172A; display: flex; align-items: center; justify-content: space-between;
  }
  .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  label.fld { display: flex; flex-direction: column; gap: 4px; font-size: 12px; font-weight: 700; color: #475569; }
  input[type="text"], select, textarea {
    width: 100%; border: 1px solid #CBD5E1; border-radius: 7px; padding: 7px 10px;
    font-size: 13px; font-family: inherit; color: #0F172A; background: #FFF;
  }
  textarea { resize: vertical; min-height: 68px; line-height: 1.5; }
  input:focus, select:focus, textarea:focus { outline: none; border-color: #2563EB; box-shadow: 0 0 0 2px rgba(37,99,235,0.14); }
  .item-box {
    background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 12px;
    display: flex; flex-direction: column; gap: 8px;
  }
  .mini-btn {
    border: 1px solid #CBD5E1; background: #FFF; color: #334155; padding: 3px 9px; border-radius: 6px;
    font-size: 11.5px; font-weight: 700; cursor: pointer;
  }
  .mini-btn:hover { background: #EFF6FF; color: #1D4ED8; border-color: #93C5FD; }
  .mini-btn.danger:hover { background: #FEF2F2; color: #DC2626; border-color: #FCA5A5; }
  .switch-row { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; font-size: 13px; font-weight: 600; color: #334155; }
  .preview-pane {
    background: #1E293B; overflow-y: auto; padding: 24px; display: flex; flex-direction: column; align-items: center; gap: 12px;
  }
  .preview-tip { color: #CBD5E1; font-size: 12.5px; }
  .sheet-wrap {
    width: 794px; background: #FFF; border-radius: 6px; overflow: hidden;
    box-shadow: 0 24px 60px rgba(0,0,0,0.45); transform-origin: top center;
  }
  iframe#previewFrame { width: 794px; height: 1123px; border: none; display: block; background: #FFF; }
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <span>CN-Resume-Ops Studio</span>
      <span class="pill">100% 本地隐私</span>
    </div>
    <div class="actions">
      <span class="status" id="statusTxt">就绪</span>
      <button class="btn" onclick="saveJson()">保存 JSON</button>
      <button class="btn primary" onclick="exportPdf(false)">导出正式 PDF</button>
      <button class="btn" onclick="exportDocx(false)">导出 Word (.docx)</button>
      <button class="btn green" onclick="exportPdf(true)">导出脱敏 PDF</button>
    </div>
  </div>

  <div class="workspace">
    <div class="editor">
      <div class="panel">
        <h3>样式与模式</h3>
        <div class="grid2">
          <label class="fld">版式骨架（8 套）
            <select id="f_theme" onchange="syncAndPreview()">
              <option value="tech">tech · 现代单栏（研发/AI/产品）</option>
              <option value="classic">classic · 经典居中衬线（金融/咨询/外企）</option>
              <option value="minimal">minimal · 极简色块左杠（运营/品牌/设计）</option>
              <option value="sidebar">sidebar · 现代双栏 30/70（全栈/设计/跨境）</option>
              <option value="executive">executive · 高管深色通栏（总监/KA/战略）</option>
              <option value="formal">formal · 经典全框表格（国企/央企/银行）</option>
              <option value="academic">academic · 学术论文衬线（科研/高校/医学）</option>
              <option value="compact">compact · 高密度单页（资深/硬科技）</option>
            </select>
          </label>
          <label class="fld">商务主色板（6 色）
            <select id="f_accent" onchange="syncAndPreview()">
              <option value="">跟随版式默认</option>
              <option value="blue">科技蓝 (#1D4ED8)</option>
              <option value="slate">商务炭灰 (#1E293B)</option>
              <option value="teal">雅致松青 (#0F766E)</option>
              <option value="navy">投行藏青 (#0F294A)</option>
              <option value="burgundy">学术勃艮第 (#7F1D1D)</option>
              <option value="indigo">高级靛蓝 (#4338CA)</option>
            </select>
          </label>
          <label class="fld">求职类型
            <select id="f_ctype" onchange="syncAndPreview()">
              <option value="experienced">社招（经历优先）</option>
              <option value="campus">校招/应届生（教育置顶）</option>
            </select>
          </label>
          <label class="fld">简历语言 / 页数
            <div style="display:flex;gap:6px;">
              <select id="f_lang" onchange="syncAndPreview()" style="width:44%;">
                <option value="zh">中文简历</option>
                <option value="en">English</option>
              </select>
              <select id="f_pages" onchange="syncAndPreview()" style="flex:1;">
                <option value="1">严格 1 页</option>
                <option value="2">允许 2 页</option>
              </select>
            </div>
          </label>
        </div>
        <div class="switch-row">
          <label><input type="checkbox" id="f_anon" onchange="syncAndPreview()" /> 预览脱敏效果</label>
          <label class="mini-btn" style="cursor:pointer;">上传一寸证件照 <input type="file" id="f_photo" accept=".jpg,.jpeg,.png,.webp" style="display:none;" onchange="handlePhoto(this)" /></label>
          <button class="mini-btn danger" onclick="clearPhoto()">移除证件照</button>
        </div>
      </div>

      <div class="panel">
        <h3>基本信息</h3>
        <div class="grid2">
          <label class="fld">姓名<input type="text" id="b_name" oninput="debouncedPreview()" /></label>
          <label class="fld">求职意向<input type="text" id="b_target_role" oninput="debouncedPreview()" /></label>
          <label class="fld">工作年限（社招）<input type="text" id="b_years_of_exp" placeholder="如：3年经验" oninput="debouncedPreview()" /></label>
          <label class="fld">学历摘要<input type="text" id="b_education_brief" placeholder="如：统招本科·计算机" oninput="debouncedPreview()" /></label>
          <label class="fld">所在城市<input type="text" id="b_city" oninput="debouncedPreview()" /></label>
          <label class="fld">政治面貌/年龄（可选）<input type="text" id="b_political_status" placeholder="如：中共党员" oninput="debouncedPreview()" /></label>
          <label class="fld">手机号<input type="text" id="b_phone" oninput="debouncedPreview()" /></label>
          <label class="fld">邮箱<input type="text" id="b_email" oninput="debouncedPreview()" /></label>
          <label class="fld">到岗状态<input type="text" id="b_status" oninput="debouncedPreview()" /></label>
          <label class="fld">主页链接（逗号分隔）<input type="text" id="b_links" oninput="debouncedPreview()" /></label>
        </div>
      </div>

      <div class="panel">
        <h3>核心优势（支持 **加粗**，建议 2 行内）</h3>
        <textarea id="f_summary" oninput="debouncedPreview()"></textarea>
      </div>

      <div class="panel">
        <h3>工作 / 实习经历 <button class="mini-btn" onclick="addExp()">+ 新增经历</button></h3>
        <div id="expList" style="display:flex;flex-direction:column;gap:10px;"></div>
      </div>

      <div class="panel">
        <h3>核心项目 <button class="mini-btn" onclick="addProj()">+ 新增项目</button></h3>
        <div id="projList" style="display:flex;flex-direction:column;gap:10px;"></div>
      </div>

      <div class="panel">
        <h3>专业技能 <button class="mini-btn" onclick="addSkill()">+ 新增分类</button></h3>
        <div id="skillList" style="display:flex;flex-direction:column;gap:8px;"></div>
      </div>

      <div class="panel">
        <h3>教育背景 <button class="mini-btn" onclick="addEdu()">+ 新增学历</button></h3>
        <div id="eduList" style="display:flex;flex-direction:column;gap:8px;"></div>
      </div>

      <div class="panel">
        <h3>自定义扩展模块（论文/专利/证书/作品集） <button class="mini-btn" onclick="addCustomSec()">+ 新增模块</button></h3>
        <div id="customList" style="display:flex;flex-direction:column;gap:8px;"></div>
      </div>
    </div>

    <div class="preview-pane">
      <div class="preview-tip">实时单页 A4 预览（导出 PDF 时会自动执行单页自适应排版）</div>
      <div class="sheet-wrap" id="sheetWrap">
        <iframe id="previewFrame"></iframe>
      </div>
    </div>
  </div>

<script>
let DATA = {};
let PHOTO_DATA_URI = "";
let timer = null;

function setStatus(msg) { document.getElementById('statusTxt').textContent = msg; }

function escVal(v) { return (v == null ? '' : String(v)).replace(/"/g, '&quot;'); }

async function loadInitial() {
  const res = await fetch('/api/data');
  DATA = await res.json();
  populateForm();
  await refreshPreview();
}

function populateForm() {
  document.getElementById('f_theme').value = DATA.theme || 'tech';
  document.getElementById('f_accent').value = DATA.accent || '';
  document.getElementById('f_lang').value = DATA.lang === 'en' ? 'en' : 'zh';
  document.getElementById('f_ctype').value = DATA.candidate_type || 'experienced';
  document.getElementById('f_pages').value = String(Number(DATA.max_pages) >= 2 ? 2 : 1);
  const b = DATA.basic || {};
  ['name','target_role','years_of_exp','education_brief','city','political_status','phone','email','status'].forEach(k => {
    document.getElementById('b_' + k).value = b[k] || '';
  });
  document.getElementById('b_links').value = Array.isArray(b.links) ? b.links.join(', ') : (b.links || '');
  document.getElementById('f_summary').value = DATA.summary || '';
  renderExpList();
  renderProjList();
  renderSkillList();
  renderEduList();
  renderCustomList();
}

function renderExpList() {
  const box = document.getElementById('expList');
  box.innerHTML = '';
  (DATA.experience || []).forEach((e, i) => {
    const div = document.createElement('div');
    div.className = 'item-box';
    div.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="font-size:12.5px;">经历 #${i+1}</strong>
        <button class="mini-btn danger" onclick="DATA.experience.splice(${i},1);renderExpList();syncAndPreview();">删除</button>
      </div>
      <div class="grid2">
        <input type="text" placeholder="公司名称" value="${escVal(e.company)}" oninput="DATA.experience[${i}].company=this.value;debouncedPreview()" />
        <input type="text" placeholder="职位" value="${escVal(e.role)}" oninput="DATA.experience[${i}].role=this.value;debouncedPreview()" />
        <input type="text" placeholder="起止时间" value="${escVal(e.period)}" oninput="DATA.experience[${i}].period=this.value;debouncedPreview()" />
        <input type="text" placeholder="城市" value="${escVal(e.location)}" oninput="DATA.experience[${i}].location=this.value;debouncedPreview()" />
      </div>
      <textarea placeholder="每行一条业绩亮点，支持 **加粗**" oninput="DATA.experience[${i}].bullets=this.value.split('\\n').filter(Boolean);debouncedPreview()">${(e.bullets||[]).join('\n')}</textarea>`;
    box.appendChild(div);
  });
}

function renderProjList() {
  const box = document.getElementById('projList');
  box.innerHTML = '';
  (DATA.projects || []).forEach((p, i) => {
    const div = document.createElement('div');
    div.className = 'item-box';
    div.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="font-size:12.5px;">项目 #${i+1}</strong>
        <button class="mini-btn danger" onclick="DATA.projects.splice(${i},1);renderProjList();syncAndPreview();">删除</button>
      </div>
      <div class="grid2">
        <input type="text" placeholder="项目名称" value="${escVal(p.name)}" oninput="DATA.projects[${i}].name=this.value;debouncedPreview()" />
        <input type="text" placeholder="担任角色" value="${escVal(p.role)}" oninput="DATA.projects[${i}].role=this.value;debouncedPreview()" />
        <input type="text" placeholder="时间" value="${escVal(p.period)}" oninput="DATA.projects[${i}].period=this.value;debouncedPreview()" />
        <input type="text" placeholder="技术栈/工具" value="${escVal(p.tech_stack)}" oninput="DATA.projects[${i}].tech_stack=this.value;debouncedPreview()" />
      </div>
      <textarea placeholder="每行一条项目成果" oninput="DATA.projects[${i}].bullets=this.value.split('\\n').filter(Boolean);debouncedPreview()">${(p.bullets||[]).join('\n')}</textarea>`;
    box.appendChild(div);
  });
}

function renderSkillList() {
  const box = document.getElementById('skillList');
  box.innerHTML = '';
  (DATA.skills || []).forEach((s, i) => {
    const div = document.createElement('div');
    div.className = 'item-box';
    div.innerHTML = `
      <div style="display:flex;gap:8px;">
        <input type="text" style="width:36%;" placeholder="分类" value="${escVal(s.category)}" oninput="DATA.skills[${i}].category=this.value;debouncedPreview()" />
        <input type="text" style="flex:1;" placeholder="具体技能" value="${escVal(s.items)}" oninput="DATA.skills[${i}].items=this.value;debouncedPreview()" />
        <button class="mini-btn danger" onclick="DATA.skills.splice(${i},1);renderSkillList();syncAndPreview();">删</button>
      </div>`;
    box.appendChild(div);
  });
}

function renderEduList() {
  const box = document.getElementById('eduList');
  box.innerHTML = '';
  (DATA.education || []).forEach((e, i) => {
    const div = document.createElement('div');
    div.className = 'item-box';
    div.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="font-size:12.5px;">学历 #${i+1}</strong>
        <button class="mini-btn danger" onclick="DATA.education.splice(${i},1);renderEduList();syncAndPreview();">删除</button>
      </div>
      <div class="grid2">
        <input type="text" placeholder="学校" value="${escVal(e.school)}" oninput="DATA.education[${i}].school=this.value;debouncedPreview()" />
        <input type="text" placeholder="学历" value="${escVal(e.degree)}" oninput="DATA.education[${i}].degree=this.value;debouncedPreview()" />
        <input type="text" placeholder="专业" value="${escVal(e.major)}" oninput="DATA.education[${i}].major=this.value;debouncedPreview()" />
        <input type="text" placeholder="起止时间" value="${escVal(e.period)}" oninput="DATA.education[${i}].period=this.value;debouncedPreview()" />
      </div>
      <input type="text" placeholder="GPA / 奖学金 / 荣誉（可选）" value="${escVal(e.honors)}" oninput="DATA.education[${i}].honors=this.value;debouncedPreview()" />`;
    box.appendChild(div);
  });
}

function renderCustomList() {
  const box = document.getElementById('customList');
  box.innerHTML = '';
  (DATA.custom_sections || []).forEach((c, i) => {
    const div = document.createElement('div');
    div.className = 'item-box';
    const lines = (c.items || []).map(x => typeof x === 'string' ? x : ((x.heading || '') + ' ' + (x.period || ''))).join('\n');
    div.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
        <input type="text" style="flex:1;" placeholder="模块标题（如：代表论文与专利 / 资格证书）" value="${escVal(c.title)}" oninput="DATA.custom_sections[${i}].title=this.value;debouncedPreview()" />
        <button class="mini-btn danger" onclick="DATA.custom_sections.splice(${i},1);renderCustomList();syncAndPreview();">删除</button>
      </div>
      <textarea placeholder="每行一条内容，支持 **加粗**" oninput="DATA.custom_sections[${i}].items=this.value.split('\\n').filter(Boolean);debouncedPreview()">${lines}</textarea>`;
    box.appendChild(div);
  });
}

function addExp() { (DATA.experience = DATA.experience || []).push({company:'',role:'',period:'',location:'',bullets:['']}); renderExpList(); }
function addProj() { (DATA.projects = DATA.projects || []).push({name:'',role:'',period:'',tech_stack:'',bullets:['']}); renderProjList(); }
function addSkill() { (DATA.skills = DATA.skills || []).push({category:'',items:''}); renderSkillList(); }
function addEdu() { (DATA.education = DATA.education || []).push({school:'',degree:'',major:'',period:'',honors:''}); renderEduList(); }
function addCustomSec() { (DATA.custom_sections = DATA.custom_sections || []).push({title:'资格证书与荣誉',items:['']}); renderCustomList(); }

function collectTopFields() {
  DATA.theme = document.getElementById('f_theme').value;
  const acc = document.getElementById('f_accent').value;
  if (acc) DATA.accent = acc; else delete DATA.accent;
  DATA.lang = document.getElementById('f_lang').value;
  DATA.candidate_type = document.getElementById('f_ctype').value;
  DATA.max_pages = Number(document.getElementById('f_pages').value) >= 2 ? 2 : 1;
  DATA.basic = DATA.basic || {};
  ['name','target_role','years_of_exp','education_brief','city','political_status','phone','email','status'].forEach(k => {
    DATA.basic[k] = document.getElementById('b_' + k).value.trim();
  });
  const lnks = document.getElementById('b_links').value.split(/[,，]/).map(s => s.trim()).filter(Boolean);
  DATA.basic.links = lnks;
  DATA.summary = document.getElementById('f_summary').value.trim();
}

function handlePhoto(input) {
  const file = input.files && input.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => { PHOTO_DATA_URI = reader.result || ''; syncAndPreview(); };
  reader.readAsDataURL(file);
}
function clearPhoto() { PHOTO_DATA_URI = ''; if (DATA.basic) delete DATA.basic.photo; syncAndPreview(); }

function debouncedPreview() {
  clearTimeout(timer);
  timer = setTimeout(syncAndPreview, 180);
}

async function syncAndPreview() {
  collectTopFields();
  await refreshPreview();
}

async function refreshPreview() {
  setStatus('刷新预览...');
  const anon = document.getElementById('f_anon').checked;
  const res = await fetch('/api/preview', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({data: DATA, anonymize: anon, photo_data_uri: PHOTO_DATA_URI})
  });
  const html = await res.text();
  document.getElementById('previewFrame').srcdoc = html;
  setStatus('预览已同步');
}

async function saveJson() {
  collectTopFields();
  setStatus('保存中...');
  const res = await fetch('/api/save', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({data: DATA})
  });
  const j = await res.json();
  setStatus(j.ok ? '✓ 已保存到本地 JSON' : ('保存失败: ' + j.error));
}

async function exportPdf(anonymize) {
  collectTopFields();
  setStatus(anonymize ? '正在生成脱敏 PDF...' : '正在渲染单页正式 PDF...');
  const res = await fetch('/api/export_pdf', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({data: DATA, anonymize: anonymize, photo_data_uri: PHOTO_DATA_URI})
  });
  if (!res.ok) {
    setStatus('导出失败: ' + await res.text());
    return;
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const nm = (DATA.basic && DATA.basic.name) || 'resume';
  const role = (DATA.basic && DATA.basic.target_role) || '简历';
  a.href = url;
  a.download = (anonymize ? `${nm[0] || '候'}同学-脱敏分享版` : `${nm}-${role}`).replace(/[\\/:*?"<>|]/g, '_') + '.pdf';
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
  setStatus('✓ PDF 已下载');
}

async function exportDocx(anonymize) {
  collectTopFields();
  setStatus('正在导出 Word (.docx)...');
  const res = await fetch('/api/export_docx', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({data: DATA, anonymize: anonymize, photo_data_uri: PHOTO_DATA_URI})
  });
  if (!res.ok) {
    setStatus('Word 导出失败: ' + await res.text());
    return;
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const nm = (DATA.basic && DATA.basic.name) || 'resume';
  const role = (DATA.basic && DATA.basic.target_role) || '简历';
  a.href = url;
  a.download = `${nm}-${role}`.replace(/[\\/:*?"<>|]/g, '_') + '.docx';
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
  setStatus('✓ Word (.docx) 已下载');
}

function fitScale() {
  const pane = document.querySelector('.preview-pane');
  const wrap = document.getElementById('sheetWrap');
  if (!pane || !wrap) return;
  const avail = pane.clientWidth - 48;
  const sc = Math.min(1, Math.max(0.45, avail / 794));
  wrap.style.transform = `scale(${sc})`;
  wrap.style.height = Math.round(1123 * sc) + 'px';
}
window.addEventListener('resize', fitScale);
loadInitial().then(fitScale);
</script>
</body>
</html>"""


def make_handler(json_path: str):
    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                self._send(200, STUDIO_HTML.encode("utf-8"), "text/html; charset=utf-8")
            elif path == "/api/data":
                with open(json_path, "r", encoding="utf-8") as f:
                    raw = f.read().encode("utf-8")
                self._send(200, raw, "application/json; charset=utf-8")
            else:
                self._send(404, b"Not Found", "text/plain")

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            path = urlparse(self.path).path

            if path == "/api/preview":
                data = payload.get("data") or {}
                anon = bool(payload.get("anonymize"))
                photo_uri = "" if anon else str(payload.get("photo_data_uri") or "")
                if not photo_uri and not anon and isinstance(data.get("basic"), dict):
                    photo_uri = rp.load_safe_photo_data_uri(data["basic"].get("photo"))
                if anon:
                    data = rp.anonymize_data(data)
                html_str = rp.build_resume_html(data, photo_uri=photo_uri)
                self._send(200, html_str.encode("utf-8"), "text/html; charset=utf-8")

            elif path == "/api/save":
                data = payload.get("data") or {}
                with open(json_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                self._send(200, json.dumps({"ok": True}).encode("utf-8"), "application/json; charset=utf-8")

            elif path == "/api/export_pdf":
                data = payload.get("data") or {}
                anon = bool(payload.get("anonymize"))
                photo_data_uri = str(payload.get("photo_data_uri") or "")
                try:
                    with tempfile.TemporaryDirectory() as tmpd:
                        tmp_json = os.path.join(tmpd, "resume.json")
                        tmp_pdf = os.path.join(tmpd, "out.pdf")
                        photo_file = None
                        if photo_data_uri and not anon and photo_data_uri.startswith("data:image/"):
                            header, b64 = photo_data_uri.split(",", 1)
                            ext = ".png" if "png" in header else (".webp" if "webp" in header else ".jpg")
                            photo_file = os.path.join(tmpd, "photo" + ext)
                            with open(photo_file, "wb") as pf:
                                pf.write(base64.b64decode(b64))
                        with open(tmp_json, "w", encoding="utf-8") as jf:
                            json.dump(data, jf, ensure_ascii=False, indent=2)
                        rp.render_pdf(
                            tmp_json,
                            tmp_pdf,
                            photo_override=photo_file,
                            anonymize=anon,
                            strict_one_page=False,
                        )
                        with open(tmp_pdf, "rb") as pf:
                            pdf_bytes = pf.read()
                    self._send(200, pdf_bytes, "application/pdf")
                except Exception as e:
                    self._send(500, str(e).encode("utf-8"), "text/plain; charset=utf-8")

            elif path == "/api/export_docx":
                data = payload.get("data") or {}
                anon = bool(payload.get("anonymize"))
                photo_data_uri = str(payload.get("photo_data_uri") or "")
                try:
                    with tempfile.TemporaryDirectory() as tmpd:
                        tmp_json = os.path.join(tmpd, "resume.json")
                        tmp_docx = os.path.join(tmpd, "out.docx")
                        photo_file = None
                        if photo_data_uri and not anon and photo_data_uri.startswith("data:image/"):
                            header, b64 = photo_data_uri.split(",", 1)
                            ext = ".png" if "png" in header else ".jpg"
                            photo_file = os.path.join(tmpd, "photo" + ext)
                            with open(photo_file, "wb") as pf:
                                pf.write(base64.b64decode(b64))
                        with open(tmp_json, "w", encoding="utf-8") as jf:
                            json.dump(data, jf, ensure_ascii=False, indent=2)
                        rd.render_docx(tmp_json, tmp_docx, photo_override=photo_file, anonymize=anon)
                        with open(tmp_docx, "rb") as df:
                            docx_bytes = df.read()
                    self._send(
                        200,
                        docx_bytes,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                except Exception as e:
                    self._send(500, str(e).encode("utf-8"), "text/plain; charset=utf-8")
            else:
                self._send(404, b"Not Found", "text/plain")

    return StudioHandler


def main():
    rp.setup_utf8_console()
    ap = argparse.ArgumentParser(description="CN-Resume-Ops Studio：零依赖本地可视化简历微调与单页 PDF 导出器")
    ap.add_argument("json_path", help="tailored_resume.json 路径")
    ap.add_argument("--port", type=int, default=8765, help="本地服务端口（默认 8765）")
    ap.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    args = ap.parse_args()

    if not os.path.isfile(args.json_path):
        print(f"[FAIL] 找不到简历 JSON 文件: {args.json_path}", file=sys.stderr)
        sys.exit(1)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(os.path.abspath(args.json_path)))
    url = f"http://127.0.0.1:{args.port}"
    print(f"CN-Resume-Ops Studio 已启动 -> {url}")
    print(f"正在编辑: {os.path.abspath(args.json_path)} (按 Ctrl+C 退出)")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStudio 已关闭。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
