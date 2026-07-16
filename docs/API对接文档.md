# 智能客服 RAG 系统对接文档

> **版本：** v1.0  
> **更新日期：** 2026-07-15  
> **后端地址：** `http://localhost:8000`（生产环境请替换为实际域名）

---

## 一、系统概述

### 1.1 这是什么？

基于 **RAG（检索增强生成）** 技术的智能客服系统：

```
用户提问 → 检索企业知识库 → AI 基于知识库内容回答
```

**核心能力：**
- 📚 基于企业知识库回答（非通用 AI 胡编乱造）
- 🔍 支持退款、发票、产品使用等业务问题
- 📖 提供参考来源（答案来自哪篇文档）
- ⚡ 响应速度 < 3 秒

### 1.2 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 后端框架 | FastAPI (Python) | 高性能异步 Web 框架 |
| 向量模型 | BGE-large-zh-v1.5 | 中文语义向量化 |
| 向量数据库 | ChromaDB | 文档检索 |
| 大语言模型 | DeepSeek | 答案生成 |
| 认证方式 | JWT Bearer Token | 用户身份验证 |

---

## 二、API 接口清单

### 2.1 核心问答接口（最重要）

#### POST `/api/chat/ask` - 单次问答

**用途：** 发送问题给智能客服，获取基于知识库的回答

**请求示例：**
```bash
curl -X POST http://localhost:8000/api/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "如何申请退款？"}'
```

**请求参数：**

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|:----:|------|------|
| question | string | ✅ | 用户的问题，1-1000字符 | "怎么开发票？" |

**成功响应 (200)：**
```json
{
  "answer": "根据知识库内容，申请退款的流程如下：\n1. 登录后台管理系统\n...",
  "sources": [
    {
      "content": "退款流程是...",
      "metadata": {
        "source": "test_knowledge.txt"
      }
    }
  ]
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| answer | string | AI 生成的回答（支持 Markdown） |
| sources | array | 参考来源列表（来自知识库的哪些文档） |

**错误响应：**
```json
// 400 - 参数错误
{"detail": "问题不能为空"}

// 500 - 服务内部错误
{"detail": "LLM 服务调用失败"}
```

---

### 2.2 其他接口（可选）

| 接口 | 方法 | 用途 | 是否需要认证 |
|------|------|------|:------------:|
| `/api/auth/login` | POST | 管理员登录 | ❌ |
| `/api/knowledge/upload` | POST | 上传知识库文档 | ✅ |
| `/api/knowledge/documents` | GET | 获取文档列表 | ✅ |
| `/api/knowledge/{id}` | DELETE | 删除文档 | ✅ |

> 💡 **提示：** 如果只需要问答功能，只需对接 **`/api/chat/ask`** 一个接口即可！

---

## 三、Java 对接方案

### 方案 A：后端直接调用（推荐）

**适用场景：** 需要在 Java 后端处理逻辑后再返回前端

#### 步骤 1：添加依赖

```xml
<!-- pom.xml -->
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-web</artifactId>
</dependency>
<!-- 或使用 WebClient（响应式） -->
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-webflux</artifactId>
</dependency>
```

#### 步骤 2：配置文件

```yaml
# application.yml
rag:
  service:
    url: http://localhost:8000  # RAG 服务地址
    timeout: 10s                # 超时时间
```

#### 步骤 3：创建 Service

```java
@Service
@Slf4j
public class RagChatService {

    @Value("${rag.service.url}")
    private String ragServiceUrl;

    private final RestTemplate restTemplate;

    public RagChatService(RestTemplateBuilder builder) {
        this.restTemplate = builder
            .setConnectTimeout(Duration.ofSeconds(5))
            .setReadTimeout(Duration.ofSeconds(10))
            .build();
    }

    /**
     * 调用智能客服问答接口
     *
     * @param question 用户问题
     * @return ChatResult 包含回答和参考来源
     */
    public ChatResult askQuestion(String question) {
        log.info("调用 RAG 接口, 问题: {}", question);

        // 构建请求体
        Map<String, String> requestBody = new HashMap<>();
        requestBody.put("question", question);

        try {
            // 发送请求
            ResponseEntity<ChatResult> response = restTemplate.postForEntity(
                ragServiceUrl + "/api/chat/ask",
                requestBody,
                ChatResult.class
            );

            if (response.getStatusCode().is2xxSuccessful() && response.getBody() != null) {
                log.info("RAG 回答成功");
                return response.getBody();
            }

            throw new RuntimeException("RAG 服务异常: " + response.getStatusCode());

        } catch (RestClientException e) {
            log.error("调用 RAG 失败", e);
            throw new RuntimeException("智能客服服务暂时不可用", e);
        }
    }
}
```

#### 步骤 4：定义 DTO

```java
@Data
@AllArgsConstructor
@NoArgsConstructor
public class ChatResult {
    
    /** AI 生成的回答（支持 Markdown） */
    private String answer;
    
    /** 参考来源列表 */
    private List<SourceItem> sources;
}

@Data
@AllArgsConstructor
@NoArgsConstructor
public class SourceItem {
    
    /** 参考文本片段 */
    private String content;
    
    /** 元数据（文件名等） */
    private Map<String, Object> metadata;
}
```

#### 步骤 5：Controller 层调用

```java
@RestController
@RequestMapping("/api/customer-service")
@RequiredArgsConstructor
public class CustomerServiceController {

    private final RagChatService ragChatService;

    /**
     * 智能客服问答接口（供前端调用）
     *
     * Java 系统作为中间层，转发到 RAG 服务
     * 可以在此处添加：日志记录、限流、缓存等逻辑
     */
    @PostMapping("/ask")
    public Result<ChatResult> ask(@RequestBody AskRequest request) {
        
        // 参数校验
        if (StringUtils.isBlank(request.getQuestion())) {
            return Result.fail("问题不能为空");
        }
        
        // 调用 RAG 服务
        ChatResult result = ragChatService.askQuestion(request.getQuestion());
        
        return Result.success(result);
    }
}
```

---

### 方案 B：前端直接调用（简单快速）

**适用场景：** 不经过 Java 后端，前端页面直接嵌入客服窗口

#### 方式 1：iframe 嵌入

```html
<!-- 在电商页面右下角悬浮 -->
<div id="chat-widget">
    <iframe 
        src="http://your-rag-domain.com"
        width="380"
        height="600"
        style="border:none; border-radius:12px; box-shadow:0 4px 20px rgba(0,0,0,0.15);"
    ></iframe>
</div>
```

#### 方式 2：JavaScript 调用

```javascript
// 直接调用 RAG API
async function askAI(question) {
    const response = await fetch('http://your-rag-domain.com/api/chat/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question })
    });
    
    const data = await response.json();
    
    // 渲染回答
    document.getElementById('ai-answer').innerHTML = data.answer;
    
    // 显示参考来源（可选）
    console.log('参考来源:', data.sources);
}
```

---

## 四、部署架构建议

### 开发环境

```
┌─────────────┐      ┌──────────────────┐
│ Java 电商   │ ───> │  RAG 服务        │
│ :8080       │      │  :8000           │
└─────────────┘      └──────────────────┘
```

### 生产环境（推荐）

```
                    ┌─────────────┐
                    │   Nginx     │
                    │  反向代理    │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
     ┌────────┴──┐  ┌──────┴─────┐  ┌──┴────────┐
     │ Java 电商  │  │  RAG 服务   │  │ 客服前端   │
     │ :8080     │  │  :8000     │  │ :5175     │
     └───────────┘  └────────────┘  └───────────┘
```

**Nginx 配置示例：**
```nginx
server {
    listen 80;
    server_name your-company.com;
    
    # 主站 - Java 电商
    location / {
        proxy_pass http://127.0.0.1:8080;
    }
    
    # 智能客服 API
    location /api/chat/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # 客服前端页面
    location /customer-service/ {
        proxy_pass http://127.0.0.1:5175/;
    }
}
```

---

## 五、注意事项

### 5.1 跨域问题

如果前端直接调用 RAG API，需配置 CORS：

```python
# backend-service/main.py 中已配置
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 5.2 性能优化

| 优化点 | 建议 |
|--------|------|
| 缓存 | 相同问题可缓存 5 分钟 |
| 限流 | 单 IP 每分钟最多 60 次 |
| 超时 | 设置 10 秒超时，避免阻塞 |
| 重试 | 失败自动重试 1-2 次 |

### 5.3 安全考虑

⚠️ **生产环境必须：**
- [ ] 修改默认管理员密码
- [ ] 启用 HTTPS
- [ ] 配置防火墙规则
- [ ] 设置 API Key 或 IP 白名单
- [ ] 定期备份知识库数据

---

## 六、联系支持

如有对接问题，请联系：

- **技术负责人：** [你的名字]
- **RAG 服务地址：** `http://localhost:8000`
- **API 文档：** `http://localhost:8000/docs`（Swagger UI）

---

## 附录：完整测试用例

```bash
# 1. 测试基本问答
curl -X POST http://localhost:8000/api/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "如何申请退款？"}'

# 2. 测试发票问题
curl -X POST http://localhost:8000/api/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "电子发票多久能收到？"}'

# 3. 测试空问题（应报错）
curl -X POST http://localhost:8000/api/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"question": ""}'
```