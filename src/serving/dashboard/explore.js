// Mục đích: Tab "Khai thác thêm" của dashboard: vẽ các số của kham_pha.json lấy qua /api/explore, không tính lại số nào
// (docs/7-hien-thi/huong-dan.md mục 2–3; luật tính: docs/5-phan-tich/dac-ta-kham-pha.md). Tỷ lệ, trung bình hay trung vị
// tính trên dưới min_n đơn vị mang chip "ít dữ liệu"; phần không có hàng nào vượt ngưỡng ghi "Chưa đủ dữ liệu" kèm ngưỡng.
// Nạp sau app.js, dùng các hàm chung ở đó (card, tile, empty, fmt…, esc, tip, openChart, roundedBar, horizontalBars…) và
// tự đăng ký vào RENDER. Cập nhật lần cuối: 2026-12-06.
"use strict";

(() => {
  // ------------------------------------------------------------ tiện ích riêng của tab

  const pct = (value, digits = 1) => (isNumber(value) ? fmtPct(100 * value, digits) : "–");
  const withUnit = (text, unit) => (text === "–" ? text : `${text} ${unit}`);
  const short = (title) => String(title ?? "").replace(/^Samsung Galaxy /, "Galaxy ");
  const cut = (text, n) => (text.length > n ? text.slice(0, n - 1) + "…" : text);
  const yes = (flag) => (flag ? "có" : "không");
  const when = (text) => `${String(text).replace("T", " ").slice(0, 16)} UTC`;
  // Tooltip không nhận focus bàn phím, cho ô của bảng nhiệt dày; số trong ô hay bảng đi kèm thay cho bàn phím.
  const hover = (...lines) => `data-tip="${esc(lines.filter(Boolean).join("\n"))}"`;
  // Bậc 1–6 của thang một màu (--seq-1 … --seq-6), chia đều từ 0 tới giá trị lớn nhất.
  const seqStep = (value, max) => Math.min(6, Math.floor((value / (max || 1)) * 6) + 1);
  const byDesc = (key) => (a, b) => (isNumber(b[1][key]) ? b[1][key] : -Infinity) - (isNumber(a[1][key]) ? a[1][key] : -Infinity);

  // Ngưỡng "ít dữ liệu": d.min_n của API (settings.min_opinionated, cùng ngưỡng với các tab khác), đặt lại mỗi lần vẽ.
  // API không trả thì không gắn chip, chứ không tự đặt một ngưỡng khác.
  let MIN_N = null;
  const isFew = (n) => isNumber(MIN_N) && isNumber(n) && n < MIN_N;
  /** Chip đặt ngay sau một tỷ lệ, trung bình hay trung vị tính trên n đơn vị (người viết, bình luận, lượt…), khi n < MIN_N;
   *  trong câu ghi chú thì đặt sau số đếm nền. */
  const few = (n) => (isFew(n) ? ' <span class="chip">ít dữ liệu</span>' : "");
  /** Số đã định dạng kèm chip của few(n). Ô trống ("–") không mang chip: không có số nào để cảnh báo. */
  const mark = (text, n) => (text === "–" ? text : text + few(n));
  /** Như few, cho chữ thường (gợi ý của ô số), nơi không nhận HTML. */
  const fewText = (n) => (isFew(n) ? " · ít dữ liệu" : "");
  /** Thay bảng hay biểu đồ trống khi không có hàng nào vượt ngưỡng: ghi thiếu gì, ngưỡng nào. */
  const notEnough = (html) => empty(`<strong>Chưa đủ dữ liệu.</strong> ${html}`);
  const someOrNone = (n, unit) => (n ? `hiện mới có ${fmtInt(n)} ${unit}` : `hiện chưa có ${unit} nào`);
  // Ngưỡng mà kham_pha.json không ghi, chép từ docs/5-phan-tich/dac-ta-kham-pha.md: đổi ngưỡng ở đó thì sửa cả ở đây.
  const SPEC_MIN = {
    age_models: "Chưa có máy nào có từ 1.000 bình luận biết tuổi tài khoản (đặc tả khai thác thêm mục 3.3).",
    channel_models: "Chưa có máy nào có từ 1.000 bình luận biết thông tin kênh (đặc tả khai thác thêm mục 3.3).",
    purpose_brands: "Chưa có hãng nào có từ 1.000 bình luận mang nhãn mục đích (đặc tả khai thác thêm mục 3.8).",
    lift_pairs: "30 cặp",
    cluster_docs: "Chưa có nhãn nào có từ 100 tài liệu (lời chê của người đã dùng máy, hay của bình luận báo lỗi) để gom cụm (đặc tả khai thác thêm mục 3.13).",
  };

  const AGE_NAME = { duoi_7_ngay: "Dưới 7 ngày", "7_30_ngay": "7–30 ngày", "30_ngay_1_nam": "30 ngày – 1 năm", "1_3_nam": "1–3 năm", tren_3_nam: "Trên 3 năm" };
  const CHANNEL_NAME = { 0: "0", "1_9": "1–9", "10_99": "10–99", "100_999": "100–999", "1k_99k": "1.000–99.999", tu_100k: "Từ 100.000" };
  const WEEKDAY_NAME = { thu_2: "Thứ Hai", thu_3: "Thứ Ba", thu_4: "Thứ Tư", thu_5: "Thứ Năm", thu_6: "Thứ Sáu", thu_7: "Thứ Bảy", chu_nhat: "Chủ nhật" };
  const VARIANT_NAME = { net_one_vote: "Mỗi người một phiếu", net_like: "Theo like", net_without_new_accounts: "Bỏ tài khoản mới" };
  // Mục của docs/5-phan-tich/bao-cao-kham-pha.md giải thích từng phần
  const REPORT_SECTION = { authors: 2, shared_audience: 3, brand_overlap: 3, rhythm: 4, reply_delay: 4, account_age: 4,
    author_channels: 4, data_sufficiency: 5, net_variants: 6, likes_by_aspect: 6, rebuttal: 7, purposes: 7, owner_gap: 8,
    prices: 9, upgrades: 10, co_mentions: 10, defect_clusters: 11, emoji: 12 };
  // Thứ tự thẻ trong mỗi nhóm; hai thẻ nửa trang đứng liền nhau thì cao gần bằng nhau
  const ORDER = ["authors", "reply_delay", "shared_audience", "brand_overlap", "rhythm", "account_age", "author_channels",
    "data_sufficiency", "net_variants", "likes_by_aspect", "owner_gap", "rebuttal", "purposes", "prices", "upgrades",
    "co_mentions", "emoji", "defect_clusters"];
  const rank = (name) => (ORDER.includes(name) ? ORDER.indexOf(name) : ORDER.length);

  // ------------------------------------------------------------ biểu đồ và bảng

  /** Thanh ngang của tỷ lệ 0–1, nhãn số là phần trăm. items: [{label, value, note}]. */
  function shareBars(items, label, digits = 1) {
    if (!items.length) return empty("Chưa có dữ liệu.");
    const rowH = 26, W = 560, labelW = 170, valueW = 64;
    const max = Math.max(...items.map((item) => (isNumber(item.value) ? item.value : 0)), 1e-9);
    let svg = openChart(W, items.length * rowH, label);
    items.forEach((item, i) => {
      const cy = i * rowH + rowH / 2, width = ((isNumber(item.value) ? item.value : 0) / max) * (W - labelW - valueW);
      svg += `<text x="${labelW - 10}" y="${cy + 4}" text-anchor="end">${esc(cut(String(item.label), 24))}</text>`;
      svg += `<path d="${roundedBar(labelW, cy - 8, Math.max(width, 1), 16)}" fill="var(--series-1)"/>`;
      svg += `<text class="value" x="${labelW + width + 6}" y="${cy + 4}">${pct(item.value, digits)}</text>`;
      svg += `<rect class="hit" x="0" y="${cy - rowH / 2}" width="${W}" height="${rowH}" ${tip(item.label, pct(item.value, digits), item.note)}/>`;
    });
    return svg + closeChart;
  }

  /** Cột dọc: phần bình luận theo giờ trong ngày, trục là phần trăm. */
  function hourShare(shares) {
    if (!shares.length) return empty("Chưa có dữ liệu.");
    const W = 760, H = 190, m = { l: 44, r: 8, t: 10, b: 28 };
    const values = shares.map((value) => (isNumber(value) ? 100 * value : 0));
    const top = Math.max(2, Math.ceil(Math.max(...values) / 2) * 2), every = top > 10 ? 5 : 2;
    const slot = (W - m.l - m.r) / values.length, barW = Math.min(20, slot - 2);
    const y = (p) => m.t + (1 - p / top) * (H - m.t - m.b);
    let svg = openChart(W, H, "Phần bình luận theo giờ trong ngày");
    for (let t = 0; t <= top; t += every) {
      svg += `<line class="${t === 0 ? "axis" : "grid"}" x1="${m.l}" x2="${W - m.r}" y1="${y(t)}" y2="${y(t)}"/>`;
      svg += `<text class="tick" x="${m.l - 8}" y="${y(t) + 4}" text-anchor="end">${t}%</text>`;
    }
    values.forEach((p, hour) => {
      const cx = m.l + hour * slot + slot / 2, head = y(p), r = Math.min(4, (H - m.b - head) / 2);
      if (p > 0) svg += `<path d="M${cx - barW / 2},${H - m.b}v${-(H - m.b - head - r)}q0,${-r} ${r},${-r}h${barW - 2 * r}q${r},0 ${r},${r}v${H - m.b - head - r}z" fill="var(--series-1)"/>`;
      if (hour % 3 === 0) svg += `<text class="tick" x="${cx}" y="${H - 10}" text-anchor="middle">${hour}h</text>`;
      svg += `<rect class="hit" x="${cx - slot / 2}" y="${m.t}" width="${slot}" height="${H - m.t - m.b}" ${tip(`${hour}h – ${hour + 1}h`, `${pct(shares[hour])} số bình luận hợp lệ`)}/>`;
    });
    return svg + closeChart;
  }

  /** Bảng nhiệt SVG của Jaccard giữa các máy; ô chéo (chính máy đó) tô xám. */
  function audienceHeat(matrix, authors) {
    const ids = matrix.models || [], titles = matrix.titles || [], values = matrix.values || [];
    if (!ids.length) return empty("Chưa có dữ liệu.");
    const n = ids.length, cell = 22, labelW = 150, topH = 112, W = labelW + n * cell + 72, H = topH + n * cell + 6;
    const max = Math.max(...values.flatMap((row, i) => row.filter((value, j) => i !== j && isNumber(value))), 1e-9);
    let svg = openChart(W, H, "Độ trùng khán giả giữa các máy (Jaccard)");
    titles.forEach((title, i) => {
      const cy = topH + i * cell + cell / 2, cx = labelW + i * cell + cell / 2 + 3;
      svg += `<text x="${labelW - 8}" y="${cy + 4}" text-anchor="end">${esc(short(title))}</text>`;
      svg += `<text x="${cx}" y="${topH - 6}" transform="rotate(-55 ${cx} ${topH - 6})">${esc(short(title))}</text>`;
    });
    values.forEach((row, i) => row.forEach((value, j) => {
      const x = labelW + j * cell + 1, y = topH + i * cell + 1;
      if (i === j || !isNumber(value)) {
        svg += `<rect x="${x}" y="${y}" width="${cell - 2}" height="${cell - 2}" rx="3" fill="var(--neutral-mid)"/>`;
        return;
      }
      svg += `<rect x="${x}" y="${y}" width="${cell - 2}" height="${cell - 2}" rx="3" fill="var(--seq-${seqStep(value, max)})" ${hover(
        `${titles[i]} · ${titles[j]}`, `Jaccard ${fmtNum(value, 3)}`, `Người viết: ${fmtInt(authors[ids[i]])} và ${fmtInt(authors[ids[j]])}`)}/>`;
    }));
    const ramp = [1, 2, 3, 4, 5, 6].map((k) => `<span class="swatch" style="background:var(--seq-${k});margin-right:2px"></span>`).join("");
    return `<div class="legend"><span>Jaccard: 0 ${ramp} ${fmtNum(max, 3)}</span><span><span class="swatch" style="background:var(--neutral-mid)"></span>chính máy đó</span></div>${svg}${closeChart}`;
  }

  /** Bảng nhiệt HTML. cellOf(hàng, cột) trả {value, text, lines}, {self: true} cho ô chéo, hay null khi không có. */
  function heatTable(rows, cols, cellOf, corner, rowTitle = (row) => row) {
    const cells = rows.map((row) => cols.map((col) => cellOf(row, col)));
    const max = Math.max(...cells.flat().filter((c) => c && isNumber(c.value)).map((c) => c.value), 1e-9);
    return `<div class="table-wrap"><table class="heat compact"><thead><tr><th>${esc(corner)}</th>${cols.map((col) => `<th>${esc(col)}</th>`).join("")}</tr></thead><tbody>
      ${rows.map((row, i) => `<tr><th>${esc(rowTitle(row))}</th>${cells[i].map((c) => {
        if (c && c.self) return '<td class="cell self">—</td>';
        if (!c || !isNumber(c.value)) return '<td class="cell none">·</td>';
        return `<td class="cell s${seqStep(c.value, max)}" ${hover(...(c.lines || []))}>${c.text}</td>`;
      }).join("")}</tr>`).join("")}</tbody></table></div>`;
  }

  /** Bảng cặp máy: hai máy, một cột số, cùng hãng, đối thủ khai báo. */
  function pairTable(pairs, valueName, valueOf, none = "Chưa có cặp nào.") {
    if (!pairs || !pairs.length) return notEnough(none);
    return `<div class="table-wrap"><table><thead><tr><th>Máy A</th><th>Máy B</th><th class="num">${esc(valueName)}</th><th>Cùng hãng</th><th>Đối thủ khai báo</th></tr></thead><tbody>
      ${pairs.map((p) => `<tr><td>${esc(short(p.title_a || p.a))}</td><td>${esc(short(p.title_b || p.b))}</td><td class="num">${valueOf(p)}</td><td>${yes(p.same_brand)}</td><td>${yes(p.declared_rivals)}</td></tr>`).join("")}</tbody></table></div>`;
  }

  /** Bảng máy và một tỷ lệ (top 10 của tuổi tài khoản, kênh trống). */
  function topModels(rows, key, label, none) {
    if (!rows || !rows.length) return notEnough(none);
    return `<div class="table-wrap"><table><thead><tr><th>Máy</th><th class="num">Bình luận</th><th class="num">${esc(label)}</th></tr></thead><tbody>
      ${rows.map((row) => `<tr><td>${esc(row.title || row.model)}</td><td class="num">${fmtInt(row.comments)}</td><td class="num">${pct(row[key])}</td></tr>`).join("")}</tbody></table></div>`;
  }

  const dotLegend = (aName, bName) => `<div class="legend">
    <span><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4" fill="var(--surface)" stroke="var(--series-1)" stroke-width="2"/></svg> ${esc(aName)}</span>
    <span><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" fill="var(--series-1)"/></svg> ${esc(bName)}</span>
    <span>Số bên phải: ${esc(bName)} trừ ${esc(aName)}</span></div>`;

  /** Mỗi hàng hai giá trị Net trên cùng một trục: chấm rỗng là a, chấm đặc là b. rows: [{label, title, a, b, lines}]. */
  function netPairs(rows, aName, bName, label, W = 640) {
    if (!rows.length) return empty("Chưa có dữ liệu.");
    const rowH = 28, labelW = 170, noteW = 56, plotW = W - labelW - noteW, H = rows.length * rowH + 30;
    const values = rows.flatMap((row) => [row.a, row.b]).filter(isNumber);
    const lo = Math.min(0, Math.floor(Math.min(...values) / 20) * 20), hi = Math.max(0, Math.ceil(Math.max(...values) / 20) * 20);
    const x = (value) => labelW + ((value - lo) / Math.max(hi - lo, 1)) * plotW;
    let svg = openChart(W, H, label);
    for (let t = lo; t <= hi; t += 20) {
      svg += `<line class="${t === 0 ? "axis" : "grid"}" x1="${x(t)}" x2="${x(t)}" y1="0" y2="${H - 24}"/>`;
      svg += `<text class="tick" x="${x(t)}" y="${H - 8}" text-anchor="middle">${fmtSigned(t, 0)}</text>`;
    }
    rows.forEach((row, i) => {
      const cy = i * rowH + rowH / 2, both = isNumber(row.a) && isNumber(row.b);
      svg += `<text x="${labelW - 10}" y="${cy + 4}" text-anchor="end">${esc(cut(String(row.label), 24))}</text>`;
      if (both) svg += `<line x1="${x(row.a)}" x2="${x(row.b)}" y1="${cy}" y2="${cy}" stroke="var(--axis)" stroke-width="2"/>`;
      if (isNumber(row.a)) svg += `<circle cx="${x(row.a)}" cy="${cy}" r="5" fill="var(--surface)" stroke="var(--series-1)" stroke-width="2"/>`;
      if (isNumber(row.b)) svg += `<circle cx="${x(row.b)}" cy="${cy}" r="6" fill="var(--series-1)" stroke="var(--surface)" stroke-width="2"/>`;
      // Làm tròn trước khi ghi dấu, để chênh −0,3 hiện là "0" chứ không phải "−0"
      svg += `<text class="value" x="${W}" y="${cy + 4}" text-anchor="end">${both ? fmtSigned(Math.round(row.b - row.a), 0) : "–"}</text>`;
      svg += `<rect class="hit" x="0" y="${cy - rowH / 2}" width="${W}" height="${rowH}" ${tip(row.title || row.label,
        `${aName}: ${fmtSigned(row.a)}`, `${bName}: ${fmtSigned(row.b)}`, ...(row.lines || []))}/>`;
    });
    return svg + closeChart;
  }

  /** Khoảng phân vị 25–75 của giá được nhắc (thanh), trung vị (chấm); đơn vị triệu đồng. */
  function priceRanges(rows) {
    if (!rows.length) return empty("Chưa có máy nào đủ bình luận nhắc giá.");
    const rowH = 26, W = 860, labelW = 170, noteW = 70, plotW = W - labelW - noteW, H = rows.length * rowH + 30;
    const hi = Math.max(10, Math.ceil(Math.max(...rows.map((row) => row.p75).filter(isNumber), 0) / 10) * 10);
    const x = (value) => labelW + (value / hi) * plotW;
    let svg = openChart(W, H, "Mức giá được nhắc theo máy");
    for (let t = 0; t <= hi; t += 10) {
      svg += `<line class="${t === 0 ? "axis" : "grid"}" x1="${x(t)}" x2="${x(t)}" y1="0" y2="${H - 24}"/>`;
      svg += `<text class="tick" x="${x(t)}" y="${H - 8}" text-anchor="middle">${t}</text>`;
    }
    rows.forEach((row, i) => {
      const cy = i * rowH + rowH / 2;
      svg += `<text x="${labelW - 10}" y="${cy + 4}" text-anchor="end">${esc(cut(short(row.title || row.model), 24))}</text>`;
      if (isNumber(row.p25) && isNumber(row.p75)) {
        svg += `<rect x="${x(row.p25)}" y="${cy - 5}" width="${Math.max(x(row.p75) - x(row.p25), 2)}" height="10" rx="4" fill="var(--seq-2)"/>`;
      }
      if (isNumber(row.median)) svg += `<circle cx="${x(row.median)}" cy="${cy}" r="5" fill="var(--series-1)" stroke="var(--surface)" stroke-width="2"/>`;
      svg += `<text class="tick" x="${W}" y="${cy + 4}" text-anchor="end">n = ${fmtInt(row.comments)}</text>`;
      svg += `<rect class="hit" x="0" y="${cy - rowH / 2}" width="${W}" height="${rowH}" ${tip(row.title || row.model,
        `Trung vị ${withUnit(fmtNum(row.median), "triệu")}`, `Phân vị 25 tới 75: ${fmtNum(row.p25)} – ${fmtNum(row.p75)} triệu`,
        `${fmtInt(row.comments)} bình luận có giá · ra mắt ${fmtDate(row.launch_date)}`)}/>`;
    });
    return svg + closeChart;
  }

  // ------------------------------------------------------------ tab

  function renderExplore(d) {
    const panel = $("#tab-explore");
    if (!d.available) {
      panel.innerHTML = card("", "", "Khai thác thêm từ dữ liệu bình luận", null, "", empty(esc(d.note || "Chưa nạp kết quả khai thác thêm.")));
      return;
    }
    MIN_N = isNumber(d.min_n) ? d.min_n : null;
    const s = d.sections || {}, kinds = d.kinds || {}, data = d.data || {}, names = d.label_names || {};
    const has = (name) => s[name] != null;
    const labelName = (code) => shortName(names[code] || code);
    const purposeName = (code) => (d.purpose_names || {})[code] || code;
    const nAspects = (d.aspects || []).length;
    const cards = [];   // [tên phần trong kham_pha.json, html]; nhóm theo number_kinds ở cuối hàm
    const add = (name, cls, title, note, body) => {
      if (!has(name)) return;
      const where = REPORT_SECTION[name] ? `Báo cáo mục ${REPORT_SECTION[name]}` : "";
      cards.push([name, card(cls, where, title, { illustrative: kinds[name] === "illustrative" }, note(s[name]), body(s[name]))]);
    };

    // ---------------- số đếm trực tiếp

    add("authors", "half", "Người viết và video",
      () => "Phần bình luận do nhóm người viết nhiều nhất làm ra. Một nhóm nhỏ viết phần lớn bình luận thì số đếm dễ lệch theo nhóm đó: vì vậy Q1–Q5 rút lại theo video khi tính khoảng tin cậy, và mục 6 thử cách đếm “mỗi người một phiếu”.",
      (a) => {
        if (!a.units) return notEnough("Chưa có bình luận hợp lệ nào.");
        const v = s.videos || {};
        return `<div class="tiles">${tile(fmtInt(a.units), "Người viết")}${tile(mark(pct(a.share_single), a.units), "Người viết chỉ viết một lần")}${tile(mark(fmtInt(a.median), a.units), "Bình luận trung vị mỗi người viết")}${tile(mark(pct(a.top1pct_share), a.units), "Phần bình luận của 1% người viết nhiều nhất")}${tile(mark(pct(a.top10pct_share), a.units), "Phần bình luận của 10% người viết nhiều nhất")}${tile(fmtInt(a.max), "Bình luận của người viết nhiều nhất")}</div>
          ${has("videos") ? `<h3 style="margin-top:14px">Video</h3><div class="tiles">${tile(fmtInt(v.units), "Video có bình luận hợp lệ")}${tile(mark(fmtInt(v.median), v.units), "Bình luận trung vị mỗi video")}${tile(mark(pct(v.top10pct_share), v.units), "Phần bình luận của 10% video đông nhất", `video đông nhất có ${fmtInt(v.max)} bình luận`)}</div>` : ""}`;
      });

    add("reply_delay", "half", "Reply và chủ kênh",
      (r) => {
        const c = s.reply_coverage || {};
        const coverage = has("reply_coverage") && c.reply_count_reported
          ? ` Crawler lấy được ${mark(pct(c.coverage), c.reply_count_reported)} số reply mà YouTube báo (${fmtInt(c.replies_fetched)} trên ${fmtInt(c.reply_count_reported)}), nên mọi phép đo trên chuỗi trả lời chỉ thấy phần này.` : "";
        return (r.replies ? `Thời gian từ bình luận gốc tới reply, trên ${fmtInt(r.replies)} reply có bình luận gốc hợp lệ.` : "Thời gian từ bình luận gốc tới reply.") + coverage;
      },
      (r) => {
        const c = s.creators || {}, n = r.replies;
        const delay = n ? `<div class="tiles">${tile(mark(withUnit(fmtNum(r.median_hours), "giờ"), n), "Trung vị thời gian tới reply")}${tile(mark(withUnit(fmtNum(r.p75_hours), "giờ"), n), "75% reply đến trong")}${tile(mark(withUnit(fmtNum(r.p90_hours), "giờ"), n), "90% reply đến trong")}${tile(mark(pct(r.within_1h), n), "Reply trong 1 giờ")}${tile(mark(pct(r.within_24h), n), "Reply trong 1 ngày")}${tile(mark(pct(r.within_7d), n), "Reply trong 7 ngày")}</div>`
          : notEnough("Chưa có reply nào có bình luận gốc hợp lệ.");
        return `${delay}
          ${has("creators") ? `<h3 style="margin-top:14px">Chủ kênh</h3><div class="tiles">${tile(fmtInt(c.creator_comments), "Bình luận của chủ kênh", c.creator_comments ? `${pct(c.reply_share)} là reply${fewText(c.creator_comments)}` : "")}${tile(mark(pct(c.video_share), c.videos_with_comments), "Video có chủ kênh bình luận", `${fmtInt(c.videos_with_creator)} / ${fmtInt(c.videos_with_comments)} video`)}${tile(mark(fmtInt(c.median_per_video), c.videos_with_creator), "Bình luận trung vị của chủ kênh ở mỗi video họ có viết")}</div>` : ""}`;
      });

    add("shared_audience", "", "Khán giả chung giữa các máy",
      (a) => `Khán giả của một máy là những người có bình luận dưới video chỉ nói về máy đó. Video so sánh nhiều máy bị bỏ, vì người viết dưới video “A vs B” tự thành khán giả của cả hai máy. Độ trùng của hai máy đo bằng Jaccard: số người viết chung chia cho số người viết của cả hai máy gộp lại.${a.models_considered >= 2 ? ` Bảng nhiệt gồm ${fmtInt((a.matrix && a.matrix.models || []).length)} máy nhiều người viết nhất, xếp theo phân cụm nên các máy trùng khán giả nhiều nằm cạnh nhau. Di chuột lên ô để xem số.` : ""}`,
      (a) => {
        const n = a.models_considered || 0;
        if (n < 2) return notEnough(`Cần ít nhất hai máy có từ ${fmtInt(a.min_authors)} người viết dưới video chỉ nói về máy đó, ${someOrNone(n, "máy")}.`);
        const rv = a.declared_rivals || {}, k = (Object.values(a.neighbors || {})[0] || []).length;
        // Mọi cặp trong n máy, trừ cặp đối thủ (src/analysis/explore_metadata.py): chỉ dùng để gắn chip, không hiện ra
        const otherPairs = (n * (n - 1)) / 2 - (a.rival_pairs_considered || 0);
        return `<div class="tiles">${tile(mark(pct(a.same_brand_neighbor_share), n), "Hàng xóm cùng hãng", `trung bình trong ${fmtInt(k)} máy trùng khán giả nhất của mỗi máy, trên ${fmtInt(n)} máy có từ ${fmtInt(a.min_authors)} người viết`)}${tile(mark(fmtNum(a.jaccard_median_rival_pairs, 3), a.rival_pairs_considered), "Jaccard trung vị của cặp đối thủ khai báo", `trên ${fmtInt(a.rival_pairs_considered)} cặp`)}${tile(mark(fmtNum(a.jaccard_median_other_pairs, 3), otherPairs), "Jaccard trung vị của các cặp khác")}${tile(`${fmtInt(rv.in_top_neighbors)} / ${fmtInt(rv.declared)}`, `Lượt đối thủ khai báo nằm trong ${fmtInt(k)} hàng xóm gần nhất`, `đếm theo từng máy, chỉ tính đối thủ cũng có từ ${fmtInt(a.min_authors)} người viết`)}</div>
          <div style="margin-top:12px">${audienceHeat(a.matrix || {}, a.authors_by_model || {})}</div>
          <h3 style="margin-top:14px">Các cặp trùng khán giả nhiều nhất</h3>${pairTable(a.top_pairs, "Jaccard", (p) => fmtNum(p.jaccard, 3))}`;
      });

    add("brand_overlap", "", "Người viết dưới video của nhiều hãng",
      (b) => `Mỗi ô: trong số người viết dưới video của hãng ở hàng (chỉ video một máy), bao nhiêu phần trăm cũng viết dưới video của hãng ở cột. ${fmtInt(b.authors)} người viết dưới video một máy${few(b.authors)}; ${pct(b.multi_brand_share)} trong số đó viết dưới video của từ 2 hãng trở lên. Hãng có nhiều video thì dễ được viết sang hơn.`,
      (b) => {
        const counts = b.authors_by_brand || {}, also = b.also_wrote_under || {};
        const order = Object.keys(counts).sort((x, y) => counts[y] - counts[x]);
        if (order.length < 2) {
          const min = (s.shared_audience || {}).min_authors;
          return notEnough(`Bảng cần ít nhất hai hãng có từ ${isNumber(min) ? fmtInt(min) : "1.000"} người viết dưới video một máy (đặc tả khai thác thêm mục 3.2), ${someOrNone(order.length, "hãng")}.`);
        }
        return heatTable(order, order, (row, col) => {
          if (row === col) return { self: true };
          const value = (also[row] || {})[col];
          return isNumber(value) ? { value, text: pct(value, 0), lines: [`${row} → ${col}`, `${pct(value)} người viết dưới video ${row} cũng viết dưới video ${col}`] } : null;
        }, "Hãng (số người viết)", (row) => `${row} (${fmtInt(counts[row])})`);
      });

    add("rhythm", "", "Nhịp bình luận",
      (r) => `Giờ Việt Nam, trên ${fmtInt(data.valid_comments)} bình luận hợp lệ.${r.comments_with_launch ? ` Phần theo tuần chỉ tính bình luận dưới video một máy, trong 28 ngày đầu kể từ ngày ra mắt của máy (${fmtInt(r.comments_with_launch)} bình luận${few(r.comments_with_launch)}); trung vị là ngày thứ ${fmtInt(r.median_day)} sau ra mắt.` : ""}`,
      (r) => {
        if (!data.valid_comments) return notEnough("Chưa có bình luận hợp lệ nào.");
        const week = r.comments_with_launch
          ? shareBars(Object.entries(r.week_share || {}).map(([key, value]) => ({ label: `Tuần ${key}`, value })), "Phần bình luận theo tuần sau ra mắt")
          : notEnough("Chưa có bình luận nào dưới video một máy trong 28 ngày đầu sau ngày ra mắt của máy.");
        return `<h3>Theo giờ trong ngày${few(data.valid_comments)}</h3>${hourShare(r.hour_share || [])}
        <div class="split"><div><h3>Theo thứ trong tuần${few(data.valid_comments)}</h3>${shareBars(Object.entries(r.weekday_share || {}).map(([key, value]) => ({ label: WEEKDAY_NAME[key] || key, value })), "Phần bình luận theo thứ trong tuần")}</div>
        <div><h3>Theo tuần kể từ ra mắt${few(r.comments_with_launch)}</h3>${week}</div></div>`;
      });

    add("account_age", "half", "Tuổi tài khoản lúc viết",
      (a) => (a.known
        ? `Thời điểm viết trừ ngày tạo kênh của người viết, trên ${fmtInt(a.known)} bình luận biết tuổi tài khoản${few(a.known)} (${fmtInt(a.unknown)} không biết; ${fmtInt(a.negative)} có tuổi âm, coi là lỗi dữ liệu và không tính vào trung vị). Trung vị ${withUnit(fmtInt(a.median_days), "ngày")}. Tài khoản mới là tài khoản dưới ${fmtInt(a.new_account_days)} ngày tuổi. Tỷ lệ cao chưa chứng minh có seeding.`
        : "Thời điểm viết trừ ngày tạo kênh của người viết."),
      (a) => {
        if (!a.known) return notEnough(`Chưa có bình luận nào biết ngày tạo kênh của người viết (${fmtInt(a.unknown)} bình luận không biết).`);
        return `${shareBars(Object.entries(a.bucket_share || {}).map(([key, value]) => ({ label: AGE_NAME[key] || key, value })), "Phần bình luận theo tuổi tài khoản")}
        <div class="tiles" style="margin-top:12px">${tile(mark(pct(a.new_account_share), a.known), "Bình luận từ tài khoản mới")}${tile(mark(pct(a.median_model_new_share), a.models_considered), "Trung vị theo máy", a.models_considered ? `trên ${fmtInt(a.models_considered)} máy đủ bình luận` : "chưa có máy nào đủ bình luận")}</div>
        <h3 style="margin-top:14px">Máy có phần bình luận từ tài khoản mới cao nhất</h3>${topModels(a.top_models, "new_account_share", "Từ tài khoản mới", SPEC_MIN.age_models)}`;
      });

    add("author_channels", "half", "Kênh của người viết",
      (c) => (c.known
        ? `Số người đăng ký và số video của kênh người viết, trên ${fmtInt(c.known)} bình luận biết thông tin này${few(c.known)} (${fmtInt(c.unknown)} không biết). Kênh trống là kênh 0 video và 0 người đăng ký. Phần lớn người xem YouTube không đăng video nào, nên kênh trống một mình chưa chứng minh seeding.`
        : "Số người đăng ký và số video của kênh người viết."),
      (c) => {
        if (!c.known) return notEnough(`Chưa có bình luận nào biết số người đăng ký và số video của kênh người viết (${fmtInt(c.unknown)} bình luận không biết).`);
        return `<div class="tiles">${tile(mark(pct(c.empty_share), c.known), "Bình luận từ kênh trống")}${tile(mark(pct(c.median_model_empty_share), c.models_considered), "Trung vị theo máy", c.models_considered ? `trên ${fmtInt(c.models_considered)} máy đủ bình luận` : "chưa có máy nào đủ bình luận")}</div>
        <h3 style="margin-top:14px">Số người đăng ký của kênh</h3>${shareBars(Object.entries(c.subscriber_share || {}).map(([key, value]) => ({ label: CHANNEL_NAME[key] || key, value })), "Phần bình luận theo số người đăng ký của kênh người viết")}
        <h3 style="margin-top:14px">Số video kênh đã đăng</h3>${shareBars(Object.entries(c.video_share || {}).map(([key, value]) => ({ label: CHANNEL_NAME[key] || key, value })), "Phần bình luận theo số video của kênh người viết")}
        <h3 style="margin-top:14px">Máy có phần bình luận từ kênh trống cao nhất</h3>${topModels(c.top_models, "empty_share", "Từ kênh trống", SPEC_MIN.channel_models)}`;
      });

    // ---------------- số liệu minh họa (nhãn mô hình, luật trên chữ)

    add("data_sufficiency", "", "Dữ liệu có đủ cho Q1–Q5 không",
      (x) => {
        const t = x.thresholds || {};
        return `Dùng đúng ngưỡng của code Q1–Q5: một ô (máy, khía cạnh, tuần…) đủ khi có ít nhất ${fmtInt(t.min_count)} lượt khen chê, ${fmtInt(t.min_videos)} video và ${fmtInt(t.min_effective_videos)} video hiệu dụng. Video hiệu dụng = (Σ nᵥ)² / Σ nᵥ², với nᵥ là số lượt khen chê ở video v: nếu một video chiếm gần hết số lượt thì số này gần bằng 1. Hàng mờ là máy chưa đủ cho Q1.`;
      },
      (x) => {
        const rows = (x.rows || []).slice().sort((a, b) => (b.units || 0) - (a.units || 0));
        if (!rows.length) return notEnough("Chưa có máy nào có lượt khen chê.");
        const head = '<thead><tr><th>Máy</th><th class="num">Lượt khen chê</th><th class="num">Video</th><th class="num">Video hiệu dụng</th><th>Q1 gộp 4 tuần</th><th class="num">Số tuần đủ</th><th>Đủ hai nửa tháng</th><th class="num">Khía cạnh đủ</th></tr></thead>';
        const row = (r) => `<tr class="${r.q1_overall ? "" : "dim"}"><td>${esc(r.title || r.model)}</td><td class="num">${fmtInt(r.units)}</td><td class="num">${fmtInt(r.videos)}</td><td class="num">${fmtNum(r.effective_videos)}</td>
          <td>${r.q1_overall ? '<span class="chip good">đủ</span>' : '<span class="chip">chưa đủ</span>'}</td><td class="num">${fmtInt(r.weeks_ok)}</td><td>${yes(r.halves_ok)}</td>
          <td class="num" ${tip(`${r.title || r.model}: khía cạnh đủ`, (r.aspects_ok || []).map(labelName).join(", ") || "chưa có khía cạnh nào")}>${fmtInt((r.aspects_ok || []).length)} / ${fmtInt(nAspects)}</td></tr>`;
        const table = (list) => `<div class="table-wrap"><table>${head}<tbody>${list.map(row).join("")}</tbody></table></div>`;
        return `<div class="tiles">${tile(`${fmtInt(x.q1_overall)} / ${fmtInt(x.models)}`, "Máy đủ cho Q1 khi gộp 4 tuần")}${tile(fmtInt(x.q1_all_weeks), "Máy đủ ở cả 4 tuần")}${tile(fmtInt(x.q1_halves), "Máy đủ ở cả hai nửa tháng", "tuần 1–2 và tuần 3–4")}${tile(fmtInt(x.q2_at_least_6_aspects), "Máy đủ từ 6 khía cạnh trở lên")}${tile(fmtInt(x.q2_all_aspects), `Máy đủ cả ${fmtInt(nAspects)} khía cạnh`)}</div>
          <h3 style="margin-top:14px">${rows.length > 25 ? "25 máy nhiều lượt khen chê nhất" : "Các máy, xếp theo số lượt khen chê"}</h3>${table(rows.slice(0, 25))}
          ${rows.length > 25 ? `<details class="samples"><summary>Xem ${fmtInt(rows.length - 25)} máy còn lại</summary>${table(rows.slice(25))}</details>` : ""}`;
      });

    add("net_variants", "", "Net theo nhiều cách đếm",
      (x) => `Net = 100 × (khen − chê) / (khen + chê), từ −100 (toàn chê) tới +100 (toàn khen). Với mỗi máy có từ ${fmtInt(x.min_units)} lượt khen chê, Net được tính thêm ba cách rồi so với cách bình thường: mỗi người một phiếu (một người khen một máy ở cùng một nhãn nhiều lần chỉ tính một lần), theo like (mỗi lượt nặng 1 + số like), bỏ tài khoản mới. Like là ảnh chụp lúc lấy dữ liệu: bình luận cũ có nhiều thời gian tích like hơn.`,
      (x) => {
        const rows = (x.rows || []).slice().sort((a, b) => (b.units || 0) - (a.units || 0));
        if (!rows.length) return notEnough(`Chưa có máy nào có từ ${fmtInt(x.min_units)} lượt khen chê.`);
        const titleOf = Object.fromEntries(rows.map((r) => [r.model, r.title]));
        const name = (id) => short(titleOf[id] || id);
        const summary = Object.entries(x.summary || {}).map(([key, v]) => `<tr><td>${esc(VARIANT_NAME[key] || key)}</td><td class="num">${mark(fmtNum(v.median_abs_diff), v.models)}</td>
          <td class="num">${fmtNum(v.max_abs_diff)}${v.max_model ? ` <small>(${esc(name(v.max_model))})</small>` : ""}</td><td class="num">${fmtInt(v.models_diff_ge_gap)} / ${fmtInt(v.models)}</td>
          <td>${(v.sign_flips || []).length ? esc(v.sign_flips.map(name).join(", ")) : "không có"}</td></tr>`).join("");
        const top = rows.slice(0, 25);
        const all = `<div class="table-wrap"><table><thead><tr><th>Máy</th><th class="num">Lượt khen chê</th><th class="num">Net</th><th class="num">Mỗi người một phiếu</th><th class="num">Theo like</th><th class="num">Bỏ tài khoản mới</th></tr></thead><tbody>
          ${rows.map((r) => `<tr><td>${esc(r.title || r.model)}</td><td class="num">${fmtInt(r.units)}</td><td class="num">${fmtSigned(r.net)}</td><td class="num">${fmtSigned(r.net_one_vote)}</td><td class="num">${fmtSigned(r.net_like)}</td><td class="num">${fmtSigned(r.net_without_new_accounts)}</td></tr>`).join("")}</tbody></table></div>`;
        return `<div class="table-wrap"><table><thead><tr><th>Cách đếm, so với bình thường</th><th class="num">Chênh trung vị (điểm)</th><th class="num">Chênh lớn nhất</th><th class="num">Máy chênh từ ${fmtInt(x.gap)} điểm</th><th>Máy đổi dấu</th></tr></thead><tbody>${summary}</tbody></table></div>
          <h3 style="margin-top:14px">Net bình thường và Net theo like${rows.length > 25 ? ", 25 máy nhiều lượt khen chê nhất" : ""}</h3>
          ${dotLegend("Net bình thường", "Net theo like")}
          ${netPairs(top.map((r) => ({ label: short(r.title || r.model), title: r.title || r.model, a: r.net, b: r.net_like,
            lines: [`Mỗi người một phiếu: ${fmtSigned(r.net_one_vote)}`, `Bỏ tài khoản mới: ${fmtSigned(r.net_without_new_accounts)}`, `${fmtInt(r.units)} lượt khen chê`] })),
            "Net bình thường", "Net theo like", "Net bình thường và Net theo like", 860)}
          <details class="samples"><summary>Net theo bốn cách của ${rows.length > 1 ? `cả ${fmtInt(rows.length)} máy` : "máy này"}</summary>${all}</details>`;
      });

    add("likes_by_aspect", "half", "Like trung bình theo nhãn",
      () => "Like trung bình trên một lượt khen và trên một lượt chê ở từng nhãn. Hai số chênh nhau càng nhiều thì Net theo like càng lệch khỏi Net bình thường ở nhãn đó.",
      (x) => {
        const rows = Object.entries(x).sort((a, b) => ((b[1].pos || 0) + (b[1].neg || 0)) - ((a[1].pos || 0) + (a[1].neg || 0)));
        if (!rows.length) return notEnough("Chưa có lượt khen chê nào.");
        return `<div class="table-wrap"><table><thead><tr><th>Nhãn</th><th class="num">Lượt khen</th><th class="num">Like TB / khen</th><th class="num">Lượt chê</th><th class="num">Like TB / chê</th></tr></thead><tbody>
        ${rows.map(([code, v]) => `<tr><td>${esc(labelName(code))}</td><td class="num">${fmtInt(v.pos)}</td><td class="num">${mark(fmtNum(v.mean_likes_pos, 2), v.pos)}</td><td class="num">${fmtInt(v.neg)}</td><td class="num">${mark(fmtNum(v.mean_likes_neg, 2), v.neg)}</td></tr>`).join("")}</tbody></table></div>`;
      });

    add("rebuttal", "", "Reply phản bác bình luận gốc",
      (x) => `So reply với bình luận gốc của nó ở từng (máy, nhãn) mà cả hai cùng khen hay chê; ${fmtInt(x.replies_compared)} cặp (reply, bình luận gốc) có ít nhất một lượt so như vậy. Hai bên ngược thái độ là phản bác, cùng thái độ là đồng tình, một bên vừa khen vừa chê là lẫn. Tỷ lệ phản bác = phản bác / (phản bác + đồng tình); chỉ báo nhóm có từ ${fmtInt(x.min_pairs)} lượt phản bác hay đồng tình. Reply có thể cãi lý do mà không cãi thái độ, nên đây là cách đo gần đúng.`,
      (x) => {
        const o = x.overall || {};
        const counts = (v) => `${fmtInt(v.opposite)} phản bác, ${fmtInt(v.same)} đồng tình, ${fmtInt(v.mixed)} lẫn`;
        const compared = [o.opposite, o.same, o.mixed].every(isNumber) ? o.opposite + o.same + o.mixed : null;
        if (!compared) return notEnough("Chưa có cặp reply và bình luận gốc nào cùng khen hay chê một (máy, nhãn).");
        const decided = (o.opposite || 0) + (o.same || 0);
        const group = (entries, label, unit, digits) => (entries.length
          ? shareBars(entries.sort(byDesc("rebuttal_share")).map(([key, v]) => ({ label: unit === "nhãn" ? labelName(key) : key, value: v.rebuttal_share, note: counts(v) })), label, digits)
          : notEnough(`Chưa có ${unit} nào có từ ${fmtInt(x.min_pairs)} lượt phản bác hay đồng tình.`));
        return `<div class="tiles">${tile(mark(pct(o.rebuttal_share), decided), "Tỷ lệ phản bác chung", `trên ${fmtInt(decided)} lượt phản bác hay đồng tình`)}${tile(fmtInt(o.opposite), "Phản bác")}${tile(fmtInt(o.same), "Đồng tình")}${tile(fmtInt(o.mixed), "Lẫn")}</div>
          <div class="split"><div><h3>Theo nhãn</h3>${group(Object.entries(x.by_aspect || {}), "Tỷ lệ phản bác theo nhãn", "nhãn", 0)}</div>
          <div><h3>Theo hãng của video</h3>${group(Object.entries(x.by_brand || {}), "Tỷ lệ phản bác theo hãng của video", "hãng", 1)}</div></div>`;
      });

    add("purposes", "", "Mục đích bình luận",
      (x) => `Nhãn mục đích của PhoBERT, gán cho cả bình luận. Một bình luận có thể có nhiều mục đích nên tổng vượt 100%. Tính trên ${fmtInt(x.comments)} bình luận có nhãn mục đích${few(x.comments)}.`,
      (x) => {
        if (!x.comments) return notEnough("Chưa có bình luận nào có nhãn mục đích.");
        const overall = Object.entries(x.overall_share || {}).sort((a, b) => b[1] - a[1]);
        const shown = overall.filter(([, v]) => v >= 0.001), hidden = overall.filter(([, v]) => !(v >= 0.001));
        const cols = shown.slice(0, 6).map(([code]) => code);
        const brands = Object.entries(x.by_brand || {}).sort((a, b) => (b[1].comments || 0) - (a[1].comments || 0));
        const lift = x.lift || {};
        const liftReady = Object.keys(lift).filter((purpose) => Object.keys(lift[purpose] || {}).length);
        const liftMissing = Object.keys(lift).filter((purpose) => !liftReady.includes(purpose));
        const liftTable = (purpose) => `<div><h3>${esc(purposeName(purpose))}</h3><div class="table-wrap"><table><thead><tr><th>Nhãn</th><th class="num">Độ nâng</th><th class="num">Cặp</th></tr></thead><tbody>
          ${Object.entries(lift[purpose] || {}).sort(byDesc("lift")).slice(0, 5).map(([code, v]) => `<tr><td>${esc(labelName(code))}</td><td class="num">${fmtNum(v.lift, 2)}</td><td class="num">${fmtInt(v.pairs)}</td></tr>`).join("")}</tbody></table></div></div>`;
        const byBrand = brands.length
          ? `<div class="table-wrap"><table><thead><tr><th>Hãng</th><th class="num">Bình luận</th>${cols.map((c) => `<th class="num">${esc(purposeName(c))}</th>`).join("")}</tr></thead><tbody>
          ${brands.map(([brand, v]) => `<tr><td>${esc(brand)}</td><td class="num">${fmtInt(v.comments)}</td>${cols.map((c) => `<td class="num">${pct((v.share || {})[c])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
          : notEnough(SPEC_MIN.purpose_brands);
        const lifts = liftReady.length
          ? `<p class="card-note">Độ nâng của một nhãn = phần của nó trong các bình luận có mục đích đó, chia cho phần của nó trong mọi bình luận. Lớn hơn 1 là nhãn đó xuất hiện nhiều hơn mức chung. Mỗi bảng là 5 nhãn có độ nâng cao nhất.</p>
          <div class="split">${liftReady.map(liftTable).join("")}</div>
          ${liftMissing.length ? `<p class="card-note" style="margin:8px 0 0">Chưa có nhãn nào đủ ${SPEC_MIN.lift_pairs} để tính độ nâng của: ${esc(liftMissing.map(purposeName).join(", "))}.</p>` : ""}`
          : notEnough(`Chưa có nhãn nào có từ ${SPEC_MIN.lift_pairs} mang mục đích ${esc(Object.keys(lift).map((p) => purposeName(p).toLowerCase()).join(", ") || "hỏi, đề nghị, báo lỗi")} (đặc tả khai thác thêm mục 3.8).`);
        return `<div class="split"><div><h3>Toàn kho${few(x.comments)}</h3>${shareBars(shown.map(([code, value]) => ({ label: purposeName(code), value })), "Phần bình luận theo mục đích")}
            ${hidden.length ? `<p class="card-note" style="margin:6px 0 0">Dưới 0,1%, không vẽ: ${esc(hidden.map(([code]) => purposeName(code)).join(", "))}.</p>` : ""}</div>
          <div><h3>Ở reply so với ở bình luận gốc</h3><div class="tiles">${Object.entries(x.argue_reply_vs_top || {}).map(([code, v]) => tile(mark(pct(v.reply), x.comments), `${purposeName(code)} ở reply`, `ở bình luận gốc: ${pct(v.top, 2)}`)).join("")}</div></div></div>
          <h3 style="margin-top:14px">Theo hãng của video</h3>${byBrand}
          <h3 style="margin-top:14px">Nhãn nào hay được hỏi, được đề nghị, bị báo lỗi</h3>${lifts}`;
      });

    add("owner_gap", "half", "Người đã dùng máy và người còn lại",
      (x) => {
        const o = x.overall || {};
        return `PhoBERT đoán người viết đã dùng máy hay chưa; đầu đoán này chưa được chấm trên nhãn người. Tính chung, người đã dùng có Net ${fmtSigned(o.owner_net, 0)} (${fmtInt(o.owner_units)} lượt${few(o.owner_units)}), người còn lại ${fmtSigned(o.other_net, 0)} (${fmtInt(o.other_units)} lượt${few(o.other_units)}). Chỉ vẽ nhãn mà mỗi bên có từ ${fmtInt(x.min_units)} lượt.`;
      },
      (x) => {
        const rows = Object.entries(x.by_aspect || {}).sort(byDesc("diff"));
        if (!rows.length) return notEnough(`Chưa có nhãn nào mà mỗi bên có từ ${fmtInt(x.min_units)} lượt.`);
        return `${dotLegend("Người còn lại", "Người đã dùng máy")}${netPairs(rows.map(([code, v]) => ({
          label: labelName(code), title: names[code] || code, a: v.other_net, b: v.owner_net,
          lines: [`${fmtInt(v.owner_units)} lượt của người đã dùng, ${fmtInt(v.other_units)} lượt của người còn lại`] })),
          "Người còn lại", "Người đã dùng máy", "Net theo nhãn của người đã dùng máy và của người còn lại")}`;
      });

    add("co_mentions", "half", "Máy được nhắc cùng nhau",
      (x) => {
        const a = x.all || {}, top = a.top || [];
        return `Hai máy được gọi tên trong cùng một bình luận; bình luận gọi tên ba máy thì tính ba cặp. Phép đo chỉ đếm cặp, không biết bên nào hơn.${top.length ? ` Có ${fmtInt(a.comments_pairs)} lượt trên ${fmtInt(a.distinct_pairs)} cặp. Trong ${top.length > 1 ? `${fmtInt(top.length)} cặp nhiều nhất` : "cặp duy nhất"}, ${pct(a.same_brand_share_top, 0)} là cặp cùng hãng, ${pct(a.declared_rival_share_top, 0)} là cặp đối thủ khai báo.` : ""}`;
      },
      (x) => {
        const a = x.all || {}, c = x.comparison || {};
        if (!(a.top || []).length) return notEnough("Chưa có bình luận nào gọi tên từ hai máy trở lên.");
        return `<h3>${(a.top || []).length > 10 ? "10 cặp nhiều nhất" : "Các cặp, nhiều nhất trước"}</h3>${pairTable((a.top || []).slice(0, 10), "Bình luận", (p) => fmtInt(p.count))}
          <details class="samples"><summary>Chỉ bình luận có nhận xét so sánh: ${fmtInt(c.comments_pairs)} lượt, ${fmtInt(c.distinct_pairs)} cặp</summary>${pairTable((c.top || []).slice(0, 10), "Bình luận", (p) => fmtInt(p.count), "Chưa có bình luận so sánh nào gọi tên từ hai máy trở lên.")}</details>`;
      });

    add("prices", "", "Giá được nhắc",
      (x) => `Luật trên chữ tìm số tiền (“25tr”, “30 triệu”, “33.990.000”…), mỗi bình luận lấy một mức giá rồi gán cho máy được gọi tên, hay cho máy của video (đặc tả khai thác thêm mục 3.10). ${fmtInt(x.comments_with_price)} bình luận hợp lệ nhắc giá (${mark(pct(x.share_of_valid), data.valid_comments)}), ${fmtInt(x.comments_assigned)} bình luận gán được máy. Giá được nhắc là hỗn hợp: giá máy mới, máy cũ, giá sửa, giá máy khác, ngân sách của người viết. Luật chưa được duyệt tay.`,
      (x) => {
        const rows = (x.rows || []).slice().sort((a, b) => (b.comments || 0) - (a.comments || 0));
        if (!rows.length) return notEnough(`Chưa có máy nào có từ ${fmtInt(x.min_comments)} bình luận nhắc giá.`);
        const top = rows.slice(0, 20).sort((a, b) => String(a.launch_date).localeCompare(String(b.launch_date)));
        return `<h3>${rows.length > 20 ? "20 máy có nhiều bình luận nhắc giá nhất" : `Các máy có từ ${fmtInt(x.min_comments)} bình luận nhắc giá`}, xếp theo ngày ra mắt</h3>
          <div class="legend"><span><svg width="18" height="10" aria-hidden="true"><rect x="0" y="1" width="18" height="8" rx="4" fill="var(--seq-2)"/></svg> phân vị 25 tới 75</span><span><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" fill="var(--series-1)"/></svg> trung vị</span><span>đơn vị: triệu đồng</span></div>
          ${priceRanges(top)}
          <details class="samples"><summary>Bảng giá của ${rows.length > 1 ? `cả ${fmtInt(rows.length)} máy` : "máy"} có từ ${fmtInt(x.min_comments)} bình luận nhắc giá</summary><div class="table-wrap"><table><thead><tr><th>Máy</th><th>Ra mắt</th><th class="num">Bình luận có giá</th><th class="num">Phân vị 25</th><th class="num">Trung vị</th><th class="num">Phân vị 75</th></tr></thead><tbody>
          ${rows.map((r) => `<tr><td>${esc(r.title || r.model)}</td><td>${fmtDate(r.launch_date)}</td><td class="num">${fmtInt(r.comments)}</td><td class="num">${fmtNum(r.p25)}</td><td class="num">${fmtNum(r.median)}</td><td class="num">${fmtNum(r.p75)}</td></tr>`).join("")}</tbody></table></div></details>`;
      });

    add("upgrades", "", "Lên đời: từ hãng nào sang hãng nào",
      (x) => `Luật bắt câu kiểu “từ A lên/sang/qua B”, “bỏ A sang B” rồi tìm tên máy hay tên hãng ở mỗi bên. Luật chưa được duyệt tay và chắc chắn bỏ sót nhiều câu. ${fmtInt(x.brand_mentions)} lần nhắc có đủ hãng ở hai bên${few(x.brand_mentions)}${x.brand_mentions ? `, ${pct(x.brand_switch_share)} trong đó là đổi hãng` : ""}. Có tên máy ở cả hai bên: ${fmtInt(x.phone_mentions)} lần nhắc, trên ${fmtInt(x.distinct_phone_pairs)} cặp.`,
      (x) => {
        const flows = x.brand_flows || [], count = {}, total = {};
        for (const f of flows) {
          count[`${f.from}|${f.to}`] = f.count;
          for (const brand of [f.from, f.to]) total[brand] = (total[brand] || 0) + f.count;
        }
        // Hãng được nhắc nhiều nhất (đi hay đến) lên đầu
        const brands = Object.keys(total).sort((a, b) => total[b] - total[a] || a.localeCompare(b));
        const pairs = x.top_pairs || [];
        const heat = brands.length
          ? heatTable(brands, brands, (row, col) => {
            const n = count[`${row}|${col}`];
            return isNumber(n) ? { value: n, text: fmtInt(n), lines: [`Từ ${row} sang ${col}`, `${fmtInt(n)} lần nhắc`] } : null;
          }, "Từ (hàng) sang (cột)")
          : notEnough("Chưa có câu lên đời nào có đủ hãng ở hai bên.");
        return `${heat}
          <h3 style="margin-top:14px">Cặp máy có từ ${fmtInt(x.min_count)} lần nhắc</h3>
          ${pairs.length ? `<div class="table-wrap"><table><thead><tr><th>Từ</th><th>Sang</th><th class="num">Lần nhắc</th></tr></thead><tbody>${pairs.map((p) => `<tr><td>${esc(p.from_title || p.from)}</td><td>${esc(p.to_title || p.to)}</td><td class="num">${fmtInt(p.count)}</td></tr>`).join("")}</tbody></table></div>` : notEnough(`Chưa có cặp máy nào có từ ${fmtInt(x.min_count)} lần nhắc.`)}`;
      });

    add("defect_clusters", "", "Cụm lời chê, gợi ý bộ loại lỗi cho Q5",
      () => "Tài liệu là lời chê của người đã dùng máy, hay của bình luận có mục đích báo lỗi; mỗi cặp (bình luận, nhãn) là một tài liệu. Code gom tài liệu của từng nhãn thành cụm theo từ hay đi cùng nhau (TF-IDF và NMF, không cần nhãn). Cụm từ đặc trưng là các từ nặng nhất của cụm, mỗi từ có trong ít nhất 5 tài liệu, nên không phải câu của một người. Đây mới là đọc sơ bộ, chưa phải bộ loại lỗi: cần người đọc mẫu và đặt tên (việc 4.4).",
      (x) => {
        const labels = Object.entries(x).sort((a, b) => (b[1].documents || 0) - (a[1].documents || 0));
        if (!labels.length) return notEnough(SPEC_MIN.cluster_docs);
        return `<p class="card-note">Mỗi khối là một nhãn: số tài liệu, rồi từng cụm với cỡ cụm (số tài liệu) và 6 cụm từ đặc trưng đầu.</p>
        <div class="split clusters">${labels.map(([code, v]) => `<div>
          <h3>${esc(labelName(code))} <span class="muted">· ${fmtInt(v.documents)} tài liệu${isNumber(v.unassigned) && v.unassigned ? `, ${fmtInt(v.unassigned)} không vào cụm nào` : ""}</span></h3>
          ${(v.clusters || []).slice().sort((p, q) => (q.size || 0) - (p.size || 0)).map((c) => `<div class="cluster"><b>${fmtInt(c.size)}</b> · ${esc((c.top_terms || []).slice(0, 6).join(", "))}</div>`).join("")}</div>`).join("")}</div>`;
      });

    add("emoji", "half", "Emoji",
      (x) => `${fmtInt(x.comments_with_emoji)} bình luận hợp lệ có emoji (${mark(pct(x.share_of_valid), data.valid_comments)}). Hai dòng dưới biểu đồ dùng nhãn PhoBERT: emoji hay gặp ở bình luận chỉ khen và ở bình luận chỉ chê.`,
      (x) => {
        if (!x.comments_with_emoji) return notEnough("Chưa có bình luận hợp lệ nào có emoji.");
        const list = (items) => (items || []).map((e) => `${esc(e.emoji)} ${fmtInt(e.count)}`).join(" · ") || "–";
        return `${horizontalBars((x.top || []).map((e) => ({ label: String(e.emoji), value: e.count })), "lần")}
          <dl class="facts" style="margin-top:12px"><dt>Chỉ khen</dt><dd>${list(x.top_positive_only)}</dd><dt>Chỉ chê</dt><dd>${list(x.top_negative_only)}</dd></dl>`;
      });

    // ---------------- ghép trang: nhóm thẻ theo number_kinds của file, trong nhóm theo ORDER

    const group = (kind) => cards.filter(([name]) => (kinds[name] || "direct") === kind)
      .sort((a, b) => rank(a[0]) - rank(b[0])).map(([, html]) => html).join("");
    const inputs = d.inputs || {};
    const linesOf = (name, unit) => (inputs[name] && isNumber(inputs[name].lines_read) ? `${fmtInt(inputs[name].lines_read)} ${unit}` : "");
    const read = [linesOf("comments", "dòng tầng 2"), linesOf("mentions", "dòng nhận xét")].filter(Boolean).join(" và ");
    // Giờ tính lấy ở manifest lúc nạp: nạp lại một file cũ thì giờ nạp mới nhưng giờ tính vẫn cũ, nhìn là biết.
    const computed = d.computed_at
      ? `Tính lúc ${esc(when(d.computed_at))}${read ? ` trên ${esc(read)}` : ""}${d.limit ? ` (chạy thử: chỉ đọc ${fmtInt(d.limit)} dòng đầu mỗi file)` : ""}.`
      : "Chưa rõ giờ tính: lúc nạp không có manifest khớp với file.";
    const intro = card("", "", "Khai thác thêm từ dữ liệu bình luận", null,
      "Thông tin có sẵn trong bình luận mà Q1–Q5 chưa dùng: like, chuỗi trả lời, người viết, tuổi tài khoản, kênh người viết, thời gian, giá, chuyện đổi máy. Số lấy nguyên từ <code>kham_pha.json</code> (bước <code>kham_pha</code> của <code>python -m src.run</code>), không huấn luyện mô hình mới. Giải thích từng số ở <code>docs/5-phan-tich/bao-cao-kham-pha.md</code>, luật tính ở <code>docs/5-phan-tich/dac-ta-kham-pha.md</code>.",
      `<div class="tiles">${tile(fmtInt(data.comments), "Bình luận trong kho")}${tile(fmtInt(data.valid_comments), "Bình luận hợp lệ", "tiếng Việt, không spam, không phải chủ kênh")}${tile(fmtInt(data.videos), "Video")}${tile(fmtInt(data.opinion_units), "Lượt khen chê", `nhãn ${d.model_version || "không ghi"}`)}</div>
       <p class="card-note" style="margin:10px 0 0">${computed} Nạp vào DB ${esc(d.loaded_at ? when(d.loaded_at) : "chưa rõ")} từ file có SHA-256 bắt đầu bằng <code>${esc(String(d.source_sha256 || "").slice(0, 12))}</code>, so được với file trên máy đã chạy.${d.n_documents > 1 ? ` DB có ${fmtInt(d.n_documents)} lần nạp (mỗi phiên bản nhãn một lần), đang hiện lần mới nhất.` : ""}${isNumber(MIN_N) ? ` Chip “ít dữ liệu”: tỷ lệ, trung bình hay trung vị tính trên dưới ${fmtInt(MIN_N)} đơn vị.` : ""}</p>`);
    const direct = group("direct"), illustrative = group("illustrative");
    panel.innerHTML = intro
      + (direct ? `<h2 class="section-title">Số đếm trực tiếp</h2><p class="section-note">Đếm thẳng từ bình luận và thông tin kênh của người viết, không dùng nhãn mô hình.</p>${direct}` : "")
      + (illustrative ? `<h2 class="section-title">Số liệu minh họa</h2><p class="section-note">Dùng nhãn ${esc(d.model_version)} chưa kiểm chứng trên nhãn người, hay luật trên chữ chưa duyệt tay. Các số này cho thấy hướng, chưa đủ để kết luận.</p>${illustrative}` : "");
  }

  RENDER.explore = renderExplore;
})();
