/** ReNovelPanel – embed ReNovel-AI into the project for novel review. */

export default function ReNovelPanel() {
  return (
    <div className="h-full flex flex-col">
      <div className="bg-gray-900 border-b border-gray-800 px-4 py-2 text-sm text-gray-400 flex items-center justify-between">
        <span>🔍 ReNovel-AI 精修工作台</span>
        <a
          href="http://localhost:8080"
          target="_blank"
          className="text-cyan-400 hover:text-cyan-300 text-xs"
        >
          在新窗口打开 ↗
        </a>
      </div>
      <iframe
        src={`http://localhost:8080?t=${Date.now()}`}
        className="flex-1 w-full border-0"
        title="ReNovel-AI"
      />
    </div>
  );
}
