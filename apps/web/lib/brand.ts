/**
 * HSAAI Brand Constants — aligned with the official design reference (index.html)
 */
export const brand = {
  companyNameAr: "HSAAI",
  companyNameEn: "HSAAI",
  platformName: "HSAAI",
  platformFullNameEn: "Hybrid Sovereign Agentic AI",
  platformFullNameAr: "الذكاء الاصطناعي الوكيلي السيادي الهجين",
  platformSubtitleAr: "منصة الذكاء الاصطناعي المؤسسي السيادي",
  taglineEn: "SOVEREIGN ENTERPRISE AI PLATFORM",
  // FIX: serve from /brand/* (public middleware path) so the official logo
  // renders on the unauthenticated login page. Original root-level path was
  // behind auth and always failed on /login.
  logoPath: "/brand/hsaai_official_logo.png",
  legacyLogoPath: "/brand/hsaai_official_logo.png",
  assistant: {
    name: "HSAAI Assistant",
    nameAr: "مساعد HSAAI المؤسسي",
    iconPath: "/brand/hsaai-assistant-circle.png",
    iconSvgPath: "/brand/hsaai-assistant-circle.svg",
    iconWebpPath: "/brand/hsaai-assistant-circle.webp",
    descriptionAr: "أيقونة دائرية رسمية للمساعد الذكي الداخلي تظهر لجميع الموظفين للاستفسار السريع داخل المنصة.",
    quickPrompts: [
      "ما سياسة الإجازات؟",
      "ابحث في مستندات المؤسسة",
      "افتح لي مساعدة تقنية",
      "لخص آخر تقرير متاح"
    ]
  },
  /** Official palette — single source of truth mirrors tailwind.config.ts */
  colors: {
    gold: "#FFC901",
    goldDark: "#765600",
    goldSoft: "#FFF7CC",
    black: "#050505",
    blackSoft: "#15181D",
    bg: "#F8F9FA",
    white: "#FFFFFF",
    border: "#E5E7EB",
    textSecondary: "#64748B",
  },
  /** Platform stats — from the official design reference (index.html) */
  stats: [
    { value: 14, labelAr: "خدمة", labelEn: "Services" },
    { value: 36, labelAr: "حاوية Docker", labelEn: "Docker Containers" },
    { value: 21, labelAr: "وكيل ذكاء", labelEn: "AI Agents" },
    { value: 142, labelAr: "فحص ناجح", labelEn: "Passed Checks" },
  ],
  footer: {
    line1Ar: "HSAAI — Hybrid Sovereign Agentic AI",
    line2Ar: "منصة الذكاء الاصطناعي المؤسسي السيادي",
    copyright: "HSAAI · Sovereign Enterprise AI Platform",
  },
} as const;
