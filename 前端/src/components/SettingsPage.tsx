/** SettingsPage – language selection and app info. */

import { useI18n, type Language } from "../i18n";

const LANGUAGES: { code: Language; label: string; flag: string }[] = [
  { code: "zh-CN", label: "中文", flag: "🇨🇳" },
  { code: "en", label: "English", flag: "🇺🇸" },
];

export default function SettingsPage() {
  const { lang, setLang, t } = useI18n();

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-white">{t("common.settings")}</h1>

      {/* Language */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-3">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
          {t("common.language")}
        </h2>
        <div className="flex gap-2">
          {LANGUAGES.map((l) => (
            <button
              key={l.code}
              onClick={() => setLang(l.code)}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 ${
                lang === l.code
                  ? "bg-cyan-700 text-white ring-2 ring-cyan-500"
                  : "bg-gray-800 text-gray-400 hover:text-gray-200 hover:bg-gray-700"
              }`}
            >
              {l.flag} {l.label}
            </button>
          ))}
        </div>
        <p className="text-xs text-gray-600">
          {lang === "zh-CN"
            ? "当前语言：中文"
            : "Current language: English"}
        </p>
      </div>

      {/* About */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-2">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
          {lang === "zh-CN" ? "关于" : "About"}
        </h2>
        <div className="text-sm text-gray-400 space-y-1">
          <p>
            <span className="text-gray-500">
              {lang === "zh-CN" ? "应用名称：" : "App: "}
            </span>
            星穹叙事弧
          </p>
          <p>
            <span className="text-gray-500">
              {lang === "zh-CN" ? "版本：" : "Version: "}
            </span>
            v0.1.0
          </p>
          <p className="text-gray-600 text-xs mt-2">
            {lang === "zh-CN"
              ? "AI 驱动角色自主演绎网文引擎"
              : "AI-Driven Character Storytelling Engine"}
          </p>
        </div>
      </div>
    </div>
  );
}
