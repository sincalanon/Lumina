import { useStore } from "@/lib/states"
import { Input } from "../ui/input"
import { LabelTitle } from "./LabelTitle"

// Options for cloud (ModelScope 魔搭 API-Inference) and local-server models:
// Qwen-Image-2.1, FLUX.2 [klein] ...
const CloudOptions = () => {
  const [settings, updateSettings] = useStore((state) => [
    state.settings,
    state.updateSettings,
  ])
  const isLocal = settings.model.name.startsWith("local/")

  return (
    <div className="flex flex-col gap-4 mt-4">
      {isLocal ? (
        <div className="flex flex-col gap-2">
          <LabelTitle
            text="本地服务地址"
            toolTip="运行 local_server（见 README）后，Lumina 把涂抹区域发到这里，由你自己的显卡推理。"
          />
          <Input
            value={settings.localApiBase ?? ""}
            placeholder="http://127.0.0.1:8190/"
            onChange={(e) => updateSettings({ localApiBase: e.target.value })}
          />
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          <LabelTitle
            text="魔搭 Token"
            toolTip="在 modelscope.cn 个人中心 > 访问令牌 获取。只保存在本机浏览器里，留空则使用启动参数 --modelscope-token 或环境变量 MODELSCOPE_TOKEN。"
            url="https://modelscope.cn/my/myaccesstoken"
          />
          <Input
            type="password"
            autoComplete="off"
            value={settings.modelscopeToken ?? ""}
            placeholder="ms-xxxxxxxx"
            onChange={(e) =>
              updateSettings({ modelscopeToken: e.target.value.trim() })
            }
          />
        </div>
      )}
      <div className="text-sm text-muted-foreground leading-relaxed">
        用画笔涂抹要处理的区域，再点运行。提示词留空就是移除涂抹的物体；
        也可以写指令，例如“把它换成一盆绿植”。涂抹区域以外的像素保持不变。
      </div>
    </div>
  )
}

export default CloudOptions
