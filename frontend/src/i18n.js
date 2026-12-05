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
  sources: "Nguồn tham khảo",
  checked: "Đã kiểm tra",
  rewritten: (n) => `Đã viết lại ${n} lần`,
  stripped: "Đã ẩn code",
  status: {
    retrieving: "Đang tìm trong tài liệu AI CUP…",
    generating: "Đang soạn gợi ý…",
    retry: "Bản nháp có quá nhiều code — đang yêu cầu viết lại thành gợi ý…",
  },
  online: "Mô hình sẵn sàng",
  offline: "Mô hình đang tắt",
  degraded: "Chỉ dùng tìm kiếm từ khoá",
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
  sources: "Sources",
  checked: "Checked",
  rewritten: (n) => `Rewritten ${n}×`,
  stripped: "Code hidden",
  status: {
    retrieving: "Searching the AI CUP documents…",
    generating: "Writing a hint…",
    retry: "The draft had too much code — asking for a hint instead…",
  },
  online: "Model online",
  offline: "Model offline",
  degraded: "Keyword search only",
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
  sources: "參考來源",
  checked: "已檢查",
  rewritten: (n) => `已改寫 ${n} 次`,
  stripped: "已隱藏程式碼",
  status: {
    retrieving: "正在搜尋 AI CUP 文件…",
    generating: "正在撰寫提示…",
    retry: "草稿程式碼太多——正在要求改寫成提示…",
  },
  online: "模型已上線",
  offline: "模型未啟動",
  degraded: "僅使用關鍵字搜尋",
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
