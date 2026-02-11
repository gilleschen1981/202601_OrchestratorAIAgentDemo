# MCP Authentication Troubleshooting

## 当前状态

✅ **已完成**:
- DSCoreMCP Agent 架构实现完成
- 支持Bearer Token和Gram-Token认证头
- 配置系统完善

❌ **认证问题**:
- API密钥配置正确但返回 401 Unauthorized
- 错误信息: `{"Message":"unauthorized access"}`

## 调试信息

### 发送的请求
```
POST https://app.getgram.ai/mcp/ds-jru-ds_core_api/tools/list
Headers:
  - Content-Type: application/json
  - Authorization: Bearer {api_key}
  - Gram-Token: {api_key}
```

### 服务器响应
```
Status: 401 Unauthorized
Body: {
  "Name": "unauthorized",
  "Message": "unauthorized access"
}
```

## 可能的原因

### 1. API密钥类型不匹配
当前使用的API密钥可能是Gram.ai平台的通用密钥，而不是MCP服务器专用的。

**解决方案**:
- 查看Gram.ai文档，确认MCP服务器的认证方式
- 可能需要在MCP服务器设置中生成专用密钥

### 2. 需要额外的认证参数
从响应头中可以看到Gram.ai支持多个自定义头：
- `Gram-Session`
- `Gram-Project`
- `Gram-Chat-ID`
- `Gram-Chat-Session`

**解决方案**:
- 检查是否需要提供Project ID
- 可能需要先创建一个Session

### 3. MCP服务器未启用
该MCP服务器可能需要在Gram.ai后台手动启用或配置访问权限。

**解决方案**:
- 登录 https://app.getgram.ai
- 检查MCP服务器设置
- 确认 `ds-jru-ds_core_api` 服务器是否已启用

## 调试步骤

### 1. 使用浏览器开发者工具
1. 登录 https://app.getgram.ai
2. 打开浏览器开发者工具（F12）
3. 查看Network标签
4. 找到对MCP服务器的请求
5. 复制实际使用的请求头

### 2. 查看Gram.ai文档
访问以下资源：
- Gram.ai官方文档
- MCP集成指南
- API认证说明

### 3. 联系Gram.ai支持
如果文档不清楚，联系Gram.ai支持团队：
- 说明要集成MCP服务器
- 提供当前的API密钥配置
- 询问正确的认证方式

## 临时解决方案

### 选项1: 使用不同的MCP服务器
如果有其他MCP服务器可用，可以更改配置：

```bash
# .env
DSCORE_MCP_SERVER_URL=https://your-other-mcp-server.com/mcp
DSCORE_MCP_API_KEY=your_other_api_key
```

### 选项2: 运行Mock模式
在解决认证问题之前，可以让Agent在Mock模式下运行，跳过实际的MCP调用。

修改 `src/agents/dscore_mcp/api/routes/a2a.py`:
```python
# 在文件顶部添加
MOCK_MODE = True  # 临时启用Mock模式

@router.post("/agent/task", response_model=A2ATaskResult)
async def handle_task(task: A2ATask, ...):
    if MOCK_MODE:
        # 返回模拟响应
        return A2ATaskResult(
            task_id=task.task_id,
            status="completed",
            result={"message": f"Mock response for {task.intent}"},
            message="Running in MOCK mode"
        )

    # ... 正常的MCP调用逻辑
```

## 更新配置的建议

一旦找到正确的认证方式，可能需要在 `config.py` 中添加：

```python
class DSCoreMCPConfig(BaseSettings):
    # ... 现有配置 ...

    # 可能需要的额外配置
    project_id: str = ""        # Gram Project ID
    session_token: str = ""     # Session Token
    auth_type: str = "bearer"   # 认证类型: bearer, session, etc.
```

## 相关资源

- [MCP官方规范](https://modelcontextprotocol.io)
- [Gram.ai平台](https://app.getgram.ai)
- [DSCoreMCP Agent实现计划](dscore_mcp_agent_plan.md)
