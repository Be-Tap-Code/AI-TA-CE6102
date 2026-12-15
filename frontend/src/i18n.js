// UI strings. Order of languages: Tiếng Việt (default) → English → 繁體中文.
export const LANGS = [
  { value: "vi", label: "VI", name: "Tiếng Việt" },
  { value: "en", label: "EN", name: "English" },
  { value: "zh-TW", label: "繁中", name: "繁體中文" },
];

export const STAGES = ["task", "data", "modeling", "submission", "review"];

const vi = {
  appTitle: "AI CUP TA",
  tagline: "Trợ giảng cho AI CUP 2026 · Phát hiện lỗi tấm pin mặt trời",
  newChat: "Cuộc trò chuyện mới",
  threads: "Lịch sử",
  noThreads: "Chưa có cuộc trò chuyện nào",
  emptyTitle: "Bạn đang gặp vướng mắc gì?",
  emptyBody:
    "Mình sẽ không đưa lời giải ngay — hãy kể ý tưởng hoặc những gì bạn đã thử, mình sẽ gợi ý từng bước một.",
  examples: [
    "Nhãn nào được phép dùng trong file nộp bài?",
    "F1_TIoU được tính như thế nào?",
    "Điểm validation của em cao nhưng leaderboard thấp, có thể do đâu?",
  ],
  placeholder: "Nêu ý tưởng / những gì bạn đã thử, rồi đặt câu hỏi…",
  send: "Gửi",
  moreHints: "Thêm gợi ý",
  newQuestion: "Câu hỏi mới",
  newQuestionArmed: "Câu hỏi tiếp theo sẽ bắt đầu lại từ gợi ý mức 1.",
  cancel: "Huỷ",
  stage: "Giai đoạn",
  stageAuto: "gợi ý tự động",
  stages: {
    task: "Đề bài & luật",
    data: "Dữ liệu",
    modeling: "Mô hình",
    submission: "Nộp bài",
    review: "Đánh giá & báo cáo",
  },
  tier: "Gợi ý",
  tiers: { 1: "Hướng đi", 2: "Gợi ý cụ thể", 3: "Ví dụ ngắn" },
  autoTier: "(tự động)",
  sources: "Nguồn tham khảo",
  checked: "Đã kiểm tra",
  rewritten: (n) => `Đã viết lại ${n} lần`,
  stripped: "Đã ẩn code",
  status: {
    retrieving: "Đang tìm trong tài liệu AI CUP…",
    searchingWeb: "Đang tìm trong tài liệu AI CUP và trên web…",
    thinking: "Đang suy nghĩ kỹ để gợi ý cho em… (có thể mất 20–60 giây)",
    critic: "Đang kiểm tra chất lượng câu trả lời…",
    rewrite: "Đang viết lại thành gợi ý phù hợp hơn…",
    generating: "Đang soạn gợi ý…",
    retry: "Bản nháp có quá nhiều code — đang yêu cầu viết lại thành gợi ý…",
  },
  online: "Mô hình sẵn sàng",
  offline: "Mô hình đang tắt",
  degraded: "Chỉ dùng tìm kiếm từ khoá",
  criticRewritten: "Đã chỉnh bởi Critic",
  webToggle: "Web",
  webToggleHint: "Tìm thêm trên web cho câu tiếp theo (nguồn bên ngoài, không chính thức)",
  webUnavailable: "Chưa cấu hình web search (AITA_TAVILY_API_KEY)",
  webSuggest: "Tài liệu AI CUP không có thông tin liên quan. Em có muốn tìm thêm trên web không? Kết quả là nguồn bên ngoài — em cần tự kiểm tra lại.",
  webSearchNow: "Tìm trên web",
  webBadge: "Nguồn web",
  webBadgeHint: "Câu trả lời có dùng nguồn bên ngoài — hãy mở link để kiểm tra",
  webError: "Không tìm được trên web",
  exportLog: "Tải log",
  verifyLog: "Kiểm tra log",
  logOk: (n) => `Log toàn vẹn (${n} bản ghi)`,
  logBad: "Log đã bị chỉnh sửa!",
  error: "Có lỗi xảy ra",
  you: "Bạn",
  theme: "Đổi giao diện sáng/tối",
  question: (n) => `Câu hỏi ${n}`,
};

const en = {
  appTitle: "AI CUP TA",
  tagline: "Teaching assistant for AI CUP 2026 · Solar panel defect detection",
  newChat: "New chat",
  threads: "History",
  noThreads: "No conversations yet",
  emptyTitle: "What are you stuck on?",
  emptyBody:
    "I won't hand you the solution — tell me your idea or what you've tried, and I'll guide you one hint at a time.",
  examples: [
    "Which labels are allowed in the submission file?",
    "How is F1_TIoU computed?",
    "My validation score is high but the leaderboard is low — why?",
  ],
  placeholder: "Share your idea / what you tried, then ask…",
  send: "Send",
  moreHints: "More hints",
  newQuestion: "New question",
  newQuestionArmed: "Your next message starts over at hint level 1.",
  cancel: "Cancel",
  stage: "Stage",
  stageAuto: "auto-suggested",
  stages: {
    task: "Task & rules",
    data: "Data",
    modeling: "Modeling",
    submission: "Submission",
    review: "Review & report",
  },
  tier: "Hint",
  tiers: { 1: "Direction", 2: "Specific hint", 3: "Short example" },
  autoTier: "(auto)",
  sources: "Sources",
  checked: "Checked",
  rewritten: (n) => `Rewritten ${n}×`,
  stripped: "Code hidden",
  status: {
    retrieving: "Searching the AI CUP documents…",
    searchingWeb: "Searching the AI CUP documents and the web…",
    thinking: "Thinking it through… (may take 20–60 s)",
    critic: "Reviewing the reply…",
    rewrite: "Rewriting it as a better hint…",
    generating: "Writing a hint…",
    retry: "The draft had too much code — asking for a hint instead…",
  },
  online: "Model online",
  offline: "Model offline",
  degraded: "Keyword search only",
  criticRewritten: "Revised by critic",
  webToggle: "Web",
  webToggleHint: "Also search the web for the next message (external, unofficial source)",
  webUnavailable: "Web search not configured (AITA_TAVILY_API_KEY)",
  webSuggest: "The AI CUP documents have nothing on this. Search the web? Results are external sources — please verify them yourself.",
  webSearchNow: "Search the web",
  webBadge: "Web source",
  webBadgeHint: "This reply uses external sources — open the links to verify",
  webError: "Web search failed",
  exportLog: "Export log",
  verifyLog: "Verify log",
  logOk: (n) => `Log intact (${n} records)`,
  logBad: "Log was modified!",
  error: "Something went wrong",
  you: "You",
  theme: "Toggle light/dark",
  question: (n) => `Question ${n}`,
};

const zhTW = {
  appTitle: "AI CUP TA",
  tagline: "AI CUP 2026 助教 · 太陽能板瑕疵檢測",
  newChat: "新對話",
  threads: "歷史紀錄",
  noThreads: "尚無對話",
  emptyTitle: "你卡在哪裡呢？",
  emptyBody: "我不會直接給你答案——先說說你的想法或已經試過什麼，我會一步一步給你提示。",
  examples: ["提交檔可以使用哪些標籤？", "F1_TIoU 是怎麼計算的？", "驗證分數很高但排行榜很低，可能是什麼原因？"],
  placeholder: "先寫下你的想法／已嘗試的做法，再提問…",
  send: "送出",
  moreHints: "更多提示",
  newQuestion: "新問題",
  newQuestionArmed: "下一則訊息會從第 1 級提示重新開始。",
  cancel: "取消",
  stage: "階段",
  stageAuto: "自動建議",
  stages: {
    task: "任務與規則",
    data: "資料",
    modeling: "模型",
    submission: "提交",
    review: "檢討與報告",
  },
  tier: "提示",
  tiers: { 1: "方向", 2: "具體提示", 3: "簡短範例" },
  autoTier: "（自動）",
  sources: "參考來源",
  checked: "已檢查",
  rewritten: (n) => `已改寫 ${n} 次`,
  stripped: "已隱藏程式碼",
  status: {
    retrieving: "正在搜尋 AI CUP 文件…",
    searchingWeb: "正在搜尋 AI CUP 文件與網路…",
    thinking: "正在仔細思考…（可能需要 20–60 秒）",
    critic: "正在檢查回覆品質…",
    rewrite: "正在改寫成更合適的提示…",
    generating: "正在撰寫提示…",
    retry: "草稿程式碼太多——正在要求改寫成提示…",
  },
  online: "模型已上線",
  offline: "模型未啟動",
  degraded: "僅使用關鍵字搜尋",
  criticRewritten: "已由審查改寫",
  webToggle: "網路",
  webToggleHint: "下一則訊息同時搜尋網路（外部、非官方來源）",
  webUnavailable: "尚未設定網路搜尋（AITA_TAVILY_API_KEY）",
  webSuggest: "AI CUP 文件中沒有相關資訊。要搜尋網路嗎？結果屬於外部來源——請自行查證。",
  webSearchNow: "搜尋網路",
  webBadge: "網路來源",
  webBadgeHint: "此回覆使用了外部來源——請點開連結查證",
  webError: "網路搜尋失敗",
  exportLog: "匯出紀錄",
  verifyLog: "驗證紀錄",
  logOk: (n) => `紀錄完整（${n} 筆）`,
  logBad: "紀錄已被修改！",
  error: "發生錯誤",
  you: "你",
  theme: "切換淺色／深色",
  question: (n) => `第 ${n} 題`,
};

export const STRINGS = { vi, en, "zh-TW": zhTW };

export function loadLang() {
  try {
    const v = localStorage.getItem("aita-lang");
    if (v && STRINGS[v]) return v;
  } catch {
    /* storage unavailable */
  }
  return "vi";
}

export function saveLang(lang) {
  try {
    localStorage.setItem("aita-lang", lang);
  } catch {
    /* storage unavailable */
  }
}
