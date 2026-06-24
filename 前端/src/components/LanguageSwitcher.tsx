/** LanguageSwitcher – toggle between zh-CN and en. */

import { useI18n } from "../i18n";

export default function LanguageSwitcher() {
  const { lang, setLang, t } = useI18n();

  const toggle = () => {
    setLang(lang === "zh-CN" ? "en" : "zh-CN");
  };

  return (
    <button
      onClick={toggle}
      className="flex items-center gap-1.5 px-2 py-1 text-xs rounded-md bg-gray-800 hover:bg-gray-700 text-gray-400 hover:text-gray-200 transition-all duration-200"
      title={t("common.language")}
    >
      <span className="transition-opacity duration-200">
        {lang === "zh-CN" ? "🇨🇳 中文" : "🇺🇸 English"}
      </span>
    </button>
  );
}
