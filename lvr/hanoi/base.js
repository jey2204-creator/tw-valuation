// 河內行情板「季報基準線」：手工整理自各家公開季報與新聞引述。單位:百萬越盾/㎡(頁面會依單位切換換算);spots 第 4 欄是數字陣列。
// 各家定義不同(淨面積或總樓地板、是否含文江大型社區、平均或中位數)，只能看趨勢與量級，不能互相直接比。
// 更新方式:每季各家報告出來後，在對應 series 的 pts 補一筆 ["2026Q4", 數字]，並在 log 加一行來源。
window.BASE = {
  updated: "2026-12-12",
  series: [
    { id: "cbre2", label: "CBRE 二手均價(公寓)", seg: "apt", kind: "二手", color: "a",
      note: "不含 VAT 與維護費",
      pts: [["2025Q1", 50], ["2025Q2", 50], ["2025Q3", 58], ["2025Q4", 62], ["2026Q2", 60]] },
    { id: "cbre1", label: "CBRE 新案均價(公寓)", seg: "apt", kind: "新案", color: "b",
      note: "不含 VAT、維護費與折扣;2025Q4 起含文江(Văn Giang)大型社區，2026Q2 為擴大後全市",
      pts: [["2025Q1", 75], ["2025Q2", 79], ["2025Q3", 91], ["2025Q4", 78], ["2026Q1", 84], ["2026Q2", 76]] },
    { id: "cw1", label: "C&W 新案均價(公寓)", seg: "apt", kind: "新案", color: "c",
      note: "2025Q4 由 3,852 美元以 26,500 換算;2026Q2 由 Q3 的季減 12% 回推",
      pts: [["2025Q4", 102], ["2026Q2", 123], ["2026Q3", 108]] },
    { id: "cwl", label: "C&W 新案均價(透天別墅)", seg: "land", kind: "新案", color: "c",
      note: "2025Q4 由 9,917 美元以 26,500 換算;2026Q2 由 Q3 的季增 11% 回推",
      pts: [["2025Q4", 263], ["2026Q2", 241], ["2026Q3", 268]] }
  ],
  spots: [
    ["2025 全年", "建設部", "公寓新案均價", [100], "年增 40%"],
    ["2025Q1", "Savills", "公寓新案 / 二手", [79, 60], "西湖郡新案 185 百萬越盾/㎡"],
    ["2026Q2", "CBRE", "公寓新案(不含文江)", [95], "季增 12%、年增 21%"],
    ["2026Q2", "CBRE", "透天別墅新案(每㎡土地)", [216], "年減 29.5%"],
    ["2026-05", "Batdongsan.com.vn", "透天開價(全河內)", [253], "年初以來持平"]
  ],
  log: [
    "CBRE Hanoi Figures 2025Q1~2026Q3(cbre.com、cbrevietnam.com)與越南媒體引述(theleader.vn、vneconomy.vn、hanoitimes.vn、vietnamnews.vn、tienphong.vn)",
    "Cushman & Wakefield Hanoi Residential MarketBeat 2025Q4、2026Q2、2026Q3(cushmanwakefield.com)",
    "Savills 2025Q1 市場報告(越南媒體引述)",
    "建設部 2025 年第 4 季與全年住宅及不動產市場報告(dtinews、vietnamnet 引述)",
    "Global Property Guide 2026 越南住宅市場分析(引述 CBRE 2026Q2)",
    "Lao Dong 2026-05 引述 Batdongsan.com.vn 開價資料"
  ]
};
