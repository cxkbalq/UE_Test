#include "UI.h"
#include "base.h"
#include "struct.h"
#include "ImGui/imgui.h"
#include "Memory_LC.h"
#include "ImGui_LC.h"

static bool is_draw = true; // 绘制开关
static bool is_speed = false; // 速度开关
static float speed = 1.0f; // 速度值
static bool is_debug = false; // 调试开关
static bool is_debug_BP = false; // BP调试开关
static bool is_debug_AI = false; // AI调试开关
static bool is_debug_approximated = false; // 距离调试开关
static char textBuffer[256] = ""; // 类名输入框
static bool is_debug_text_all = false; // 完全匹配
static bool is_debug_clean = false; // 是否清除对象
static char coordinateX[256] = ""; // 坐标输入框X
static char coordinateY[256] = ""; // 坐标输入框Y
static char coordinateZ[256] = ""; // 坐标输入框Z
static bool is_debug_tp = false; // tp 开关
static bool is_debug_tp_plus = false; // tp 开关（持续）
static bool is_debug_tp_to_me = false; // tp to me 开关
static bool is_debug_tp_to_it = false; // tp to it 开关

static DWORD64 GBase = (DWORD64)GetModuleHandleA(0); // 获取游戏基址
static int ActorCount = 0; // 对象数量
static Vector3D Translation_My = { 0, 0, 0 }; // 自身坐标
static Vector3D Translation_Object = { 0, 0, 0 }; // 对象坐标
static int Pid = GetCurrentProcessId(); // 获取当前进程ID
static FMinimalViewInfo fMinimalViewInfo={};
static float line_cx = 1.0f; // 射线粗细
static float Circle_cx = 1.0f; // 圆形粗细
static float Circle_min = 1.0f; // 圆形最小半径
static float Circle_max = 10.0f; // 圆形最大半径
static float box_cx = 1.0f; // 矩形粗细
static float text_cx = 18.0f; // 文本大小
static float text_min = 8.0f; // 文本最小大小
static float text_max = 25.0f; // 文本最大大小
static float box_yj = 0; // 矩形圆角
static ImColor Circle_color = ImColor{ 255, 255, 255, 210 }; // 圆形颜色
static ImColor line_color = ImColor{ 255, 255, 255, 150 }; // 射线颜色
static ImColor box_color = ImColor{ 255, 0, 0, 210 }; // 矩形颜色
static ImColor text_color = ImColor{ 0, 255, 0, 255 }; // 文本颜色
static int style_idx = 2; // 初始化风格选择框现行选中项 0.白色 1.蓝色 2.紫色
static float round_ = 10.0f; // 圆角半径

static void Unload() // 卸载 DLL
{
    ForceTerminateProcess(GetProcessIdByName(L"MFC_CreateRemoteThread.exe")); // 强制终止注入器进程
    ForceTerminateProcess(Pid); // 强制终止游戏进程
}


void ReadMemory(uint64_t address, void* buffer, size_t size);

#pragma once

// FVector 表示一个三维向量或三维坐标点。
// - X：X 轴分量（左右）
// - Y：Y 轴分量（前后）
// - Z：Z 轴分量（上下，高度）
struct FVector
{
    float X;
    float Y;
    float Z;
};



// FRotator 表示一个旋转，用欧拉角 (Pitch, Yaw, Roll) 存储。
// - Pitch：绕X轴旋转（上下，俯仰）
// - Yaw：绕Z轴旋转（左右，偏航）
// - Roll：绕Y轴旋转（侧倾，翻滚）
struct FRotator
{
    using UnderlyingType = float;

    float Pitch;
    float Yaw;
    float Roll;
};


struct FMinimalViewInfo
{
public:
    FVector Location;                       // 相机位置
    FRotator Rotation;                      // 相机旋转
    float FOV = 90.f;                       // 透视投影的水平FOV (单位: 度)
    float DesiredFOV = 90.f;                // 目标FOV (通常用于平滑过渡)
    float OrthoWidth = 512.f;               // 正交投影宽度
    float OrthoNearClipPlane = 0.f;         // 正交近裁剪面
    float OrthoFarClipPlane = 0.f;    // 正交远裁剪面
    float AspectRatio = 1.777778f;          // 宽高比

    bool bConstrainAspectRatio = false;     // 是否锁定宽高比
    bool bUseFieldOfViewForLOD = false;     // 是否用FOV替代LOD计算
};



static void Tp_To_Coordinate(DWORD64 Tp_Ptr, Vector3D coordinate) // 重载传送函数
{
    if (Tp_Ptr < 0xFFFFFFFF) // 判断传送指针有效性
    {
        return;
    }
    WriteFloat(Tp_Ptr + 0x1D0 + 0x0, (float)coordinate.x);
    WriteFloat(Tp_Ptr + 0x1D0 + 0x4, (float)coordinate.y);
    WriteFloat(Tp_Ptr + 0x1D0 + 0x8, (float)coordinate.z);
}


// 检查指针有效性
inline bool IsValidPtr(uint64_t ptr)
{
    return ptr > 0x1000; // 简单检查
}

// 从 PlayerCameraManager 读取 FMinimalViewInfo
FMinimalViewInfo ReadCameraInfo(uint64_t PlayerCameraManager)
{
    FMinimalViewInfo camInfo{}; // 初始化结构体

    if (!IsValidPtr(PlayerCameraManager))
        return camInfo;

    // CameraCache 通常在 +0x290
    uint64_t CameraCache = ReadLong(PlayerCameraManager + 0x290);
    if (!IsValidPtr(CameraCache))
        return camInfo;

    // FMinimalViewInfo 在 CameraCache + 0x10
    ReadMemory(CameraCache + 0x10, &camInfo, sizeof(FMinimalViewInfo));

    return camInfo;
}


void UI() {
    ImGuiStyle& style = ImGui::GetStyle(); // 获取当前样式

    // 设置圆角半径
    style.FrameRounding = round_;  // 一般控件的圆角半径
    style.ChildRounding = round_;  // 子窗口的圆角半径
    style.PopupRounding = round_;  // 弹出窗口的圆角半径
    style.ScrollbarRounding = round_;  // 滚动条的圆角半径
    style.GrabRounding = round_;  // 滑块和抓取控件的圆角半径

    ImGui::Begin("DX11 Hook");
    if (ImGui::BeginTabBar(u8"Tab"))
    {
        if (ImGui::BeginTabItem(u8"绘制"))
        {
            ImGui::Checkbox(u8"绘制总开关", &is_draw);
            ImGui::EndTabItem();
        }
        if (ImGui::BeginTabItem(u8"测试"))
        {

            ImGui::Text(u8"相机位置：X=%.2f Y=%.2f Z=%.2f", fMinimalViewInfo.Location.X, fMinimalViewInfo.Location.Y, fMinimalViewInfo.Location.Z);
            ImGui::Text(u8"相机旋转：Pitch=%.2f Yaw=%.2f Roll=%.2f", fMinimalViewInfo.Rotation.Pitch, fMinimalViewInfo.Rotation.Yaw, fMinimalViewInfo.Rotation.Roll);
            ImGui::Text(u8"相机FOV：%.2f", fMinimalViewInfo.FOV);
            //ImGui::Checkbox(u8"加速", &is_speed);
            //if (is_speed) ImGui::SliderFloat(u8"当前速度", &speed, 0.1f, 10.0f);
            //ImGui::EndTabItem();
        }
        if (ImGui::BeginTabItem(u8"设置区域"))
        {
            if (ImGui::TreeNode(u8"绘制项目"))
            {
                if (ImGui::TreeNode(u8"圆角"))
                {
                    ImGui::SliderFloat(u8"矩形圆角", &box_yj, 0.0f, 10.0f);
                    ImGui::TreePop();
                }
                if (ImGui::TreeNode(u8"粗细"))
                {
                    ImGui::SliderFloat(u8"圆形粗细", &Circle_cx, 1.0f, 10.0f);
                    ImGui::SliderFloat(u8"射线粗细", &line_cx, 1.0f, 10.0f);
                    ImGui::SliderFloat(u8"矩形粗细", &box_cx, 1.0f, 10.0f);
                    ImGui::SliderFloat(u8"文本大小", &text_cx, 8.0f, 50.0f);
                    ImGui::TreePop();
                }
                if (ImGui::TreeNode(u8"颜色"))
                {
                    ImGui::ColorEdit3(u8"射线颜色", (float*)&line_color);
                    ImGui::ColorEdit3(u8"圆形颜色", (float*)&Circle_color);
                    ImGui::ColorEdit3(u8"矩形颜色", (float*)&box_color);
                    ImGui::ColorEdit3(u8"文本颜色", (float*)&text_color);
                    ImGui::TreePop();
                }
                ImGui::TreePop();
            }
            if (ImGui::TreeNode(u8"风格"))
            {
                ImGui::SliderFloat(u8"界面圆角", &round_, 0.0f, 12.0f);
                ImGui::SliderFloat(u8"背景透明度", &style.Alpha, 0.1f, 1.0f);
                // 这里创建一个下拉列表以便选择窗体风格
                if (ImGui::Combo(u8"颜色", &style_idx, u8"白色\0蓝色\0紫色\0"))
                {
                    // 这里通过switch判断风格选择并执行相应操作
                    switch (style_idx)
                    {
                    case 0:
                        ImGui::StyleColorsLight();
                        style.Colors[ImGuiCol_Header] = ImColor(36, 54, 74, 79);
                        break;
                    case 1:
                        ImGui::StyleColorsDark();
                        break;
                    case 2:
                        ImGui::StyleColorsClassic();
                        break;
                    }
                }
                ImGui::ColorEdit3(u8"字体颜色", (float*)&style.Colors[0]);
                ImGui::TreePop();
            }
            ImGui::EndTabItem();
        }
        if (ImGui::BeginTabItem(u8"调试"))
        {
            ImGui::Checkbox(u8"遍历对象", &is_debug);
            if (is_debug) {
                ImGui::Checkbox(u8"仅绘制BP对象", &is_debug_BP); ImGui::SameLine();
                ImGui::Checkbox(u8"仅绘制AI对象", &is_debug_AI); ImGui::SameLine();
                ImGui::Checkbox(u8"仅绘制附近对象", &is_debug_approximated);
            }
            ImGui::InputText(u8"自定义过滤类名", textBuffer, sizeof(textBuffer));
            if (textBuffer[0] != '\0')
            {
                ImGui::Checkbox(u8"全词匹配", &is_debug_text_all); ImGui::SameLine();
                ImGui::Checkbox(u8"清除对象", &is_debug_clean);
                ImGui::Text(u8"将对象Tp至指定坐标：");
                ImGui::InputText(u8"坐标x", coordinateX, sizeof(coordinateX));
                ImGui::InputText(u8"坐标y", coordinateY, sizeof(coordinateY));
                ImGui::InputText(u8"坐标z", coordinateZ, sizeof(coordinateZ));
                if (ImGui::Button(u8"Tp"))
                    if (coordinateX[0] != '\0' && coordinateY[0] != '\0' && coordinateZ[0] != '\0')
                        is_debug_tp = true;
                ImGui::SameLine(); ImGui::Checkbox(u8"Tp（持续锁定）", &is_debug_tp_plus);
                if (ImGui::Button(u8"到我这来")) is_debug_tp_to_me = true;
                ImGui::SameLine();
                if (ImGui::Button(u8"到它那去")) is_debug_tp_to_it = true;
            }
            ImGui::Text(u8"进程ID：%d", Pid);
            ImGui::Text(u8"窗口句柄：%d", g_hWnd);
            ImGui::Text(u8"分辨率：%dx%d", g_width, g_height);
            ImGui::Text(u8"基址：0x%llX", GBase);
            ImGui::Text(u8"对象数量：%d", ActorCount);
            ImGui::Text(u8"自身坐标：%.2f\t%.2f\t%.2f", Translation_My.x, Translation_My.y, Translation_My.z);
            ImGui::Text(u8"自身坐标：%.2f\t%.2f\t%.2f", Translation_My.x, Translation_My.y, Translation_My.z);
            ImGui::Text(u8"对象坐标：%.2f\t%.2f\t%.2f", Translation_Object.x, Translation_Object.y, Translation_Object.z);
            ImGui::EndTabItem();
        }
    }
    ImGui::EndTabBar();

    if (ImGui::Button(u8"退出"))
        CloseHandle(CreateThread(NULL, NULL, (LPTHREAD_START_ROUTINE)Unload, NULL, NULL, NULL)); // 多线程调用卸载函数

    ImGui::End();

    DWORD64 GWorld = ReadLong(GBase + 0x446d5e0); // 获取当前世界
    uint8_t** Gname = (uint8_t**)(GBase + 0x431bac0); // 获取当前世界类名
    DWORD64 Canvas = ReadLong(GBase + 0x83ACA20); // 获取当前画布
    if (GWorld > 0xFFFFFFFF && Canvas > 0xFFFFFFFF && Gname) // 跳过空世界和空游戏实例
    {
        DWORD64 OwningGameInstance = ReadLong(GWorld + 0x180); // 获取当前世界的OwningGameInstance
        DWORD64 ULocalPlayer = ReadLong(OwningGameInstance + 0x38); // 获取当前世界的ULocalPlayer
       ULocalPlayer = ReadLong(ULocalPlayer + 0x00); // 获取第一个为自身
       DWORD64 PlayerController = ReadLong(ULocalPlayer + 0x30);//获取PlayerController
       DWORD64 Pawn = ReadLong(PlayerController + 0x250);
       DWORD64 RootComponent = ReadLong(Pawn + 0x130);
       Translation_My.x = ReadFloat(RootComponent + 0x11c + 0x0); // 获取自身位置
       Translation_My.y = ReadFloat(RootComponent + 0x11c + 0x4);
       Translation_My.z = ReadFloat(RootComponent + 0x11c + 0x8);

       //获取世界矩阵
       DWORD64 PlayerCameraManager = ReadLong(PlayerCameraManager + 0x02B8);
       DWORD64 CameraCache = ReadLong(PlayerCameraManager + 0x290);
       fMinimalViewInfo = ReadCameraInfo(PlayerCameraManager);



        DWORD64 Marix_Base = ReadLong(   + 0x20); // 获取世界矩阵基址
        double* Marix = new double[16]; // 声明世界矩阵数组
        ReadMatrixArray(Marix_Base + 0x2F0, Marix); // 读取世界矩阵

        DWORD64 UPlayer = ReadLong(OwningGameInstance + 0x38); // 获取自身对象
        UPlayer = ReadLong(UPlayer + 0x0);
        DWORD64 Acontroller = ReadLong(UPlayer + 0x30); // 获取自身控制器
        DWORD64 pawn = ReadLong(Acontroller + 0x250); // 获取基类
        //pawn = ReadLong(pawn + 0x280);
        DWORD64 Apawn = ReadLong(Acontroller + 0x250); // 偏移 0x68 为加速
        DWORD64 my_location = ReadLong(pawn + 0x1A0); // 获取自身位置基址
        //Translation_My.x = ReadDouble(my_location + 0x128 + 0x0); // 获取自身位置
        //Translation_My.y = ReadDouble(my_location + 0x128 + 0x8);
        //Translation_My.z = ReadDouble(my_location + 0x128 + 0x10);
        //if (Translation_My.x == -1 && Translation_My.y == -1 && Translation_My.z == -1) // 跳过空坐标
        //    return;

        DWORD64 GLevel = ReadLong(GWorld + 0x30); // 获取当前世界的Level
        DWORD64 ActorArray = ReadLong(GLevel + 0x98); // 获取世界对象数组头
        ActorCount = ReadInt(GLevel + 0x98 + 0x8); // 获取Actor数量
        for (int i = 0; i < ActorCount; i++) // 遍历所有Actor
        {
            DWORD64 ActorArrayPoint = ReadLong(ActorArray + 0x8 * i); // 获取单个Actor指针
            if (ActorArrayPoint < 0xFFFFFFFF) // 跳过空指针
                continue;
            DWORD64 actor_location = ReadLong(ActorArrayPoint + 0x1A0); // 获取Actor位置基址
            Translation_Object.x = ReadDouble(actor_location + 0x11c + 0x0); // 获取对象位置
            Translation_Object.y = ReadDouble(actor_location + 0x11c + 0x8);
            Translation_Object.z = ReadDouble(actor_location + 0x11c + 0x10);
            if (Translation_Object.x == 0 && Translation_Object.y == 0 && Translation_Object.z == 0) // 跳过空坐标
                continue;
            uint32_t Fname_id = ReadInt(ActorArrayPoint + 0x18); // 获取对象名称序号
            string name = FNameEntry::GetName(Gname, Fname_id); // 获取对象类名
            if (g_width == 0 || g_height == 0) // 跳过空窗口
                return ;
            float Distance = (float)Vector3D::CalculateDistance(Translation_Object, Translation_My) / 200.0f; // 计算距离
            if (textBuffer[0] != '\0' && (is_debug_text_all ? (name.compare(textBuffer) == 0) : (name.find(textBuffer) != string::npos))) // 自定义过滤类名
            {
                if (is_debug_tp) // 传送指定对象到指定坐标
                    Tp_To_Coordinate(actor_location, Vector3D{ atof(coordinateX), atof(coordinateY), atof(coordinateZ) });
                if (is_debug_tp_plus) // 持续传送指定对象到指定坐标（持续锁定）
                    Tp_To_Coordinate(actor_location, Vector3D{ atof(coordinateX), atof(coordinateY), atof(coordinateZ) });
                if (is_debug_tp_to_me) // 传送指定对象到自身坐标
                    Tp_To_Coordinate(actor_location, Translation_My);
                if (is_debug_tp_to_it) // 传送自身到指定对象坐标（传送到第一个找到的对象）
                {
                    Tp_To_Coordinate(my_location, Translation_Object);
                    is_debug_tp_to_it = false;
                }
                if (is_debug_clean) // 清除指定类名的对象
                    Tp_To_Coordinate(actor_location, Vector3D{ 0.0, 0.0, -9999.0 });
            }
            Vector2D ScreenPos = WorldToScreen_UE(Translation_Object, Marix, g_width, g_height); // 世界坐标转换为屏幕坐标
            if (ScreenPos.x == -1 && ScreenPos.y == -1) // 跳过超出屏幕范围
                continue;
            float Circel_Size = 10 - (3 * Distance); // 计算圆形大小
            if (Circel_Size < 2) // 圆形大小过小
                Circel_Size = 2;
            if (Circel_Size > 10) // 圆形大小过大
                Circel_Size = 10;
            double Text_Size = 30 - (4 * Distance); // 计算文字大小
            if (Text_Size < 16) // 文字大小过小
                Text_Size = 16;
            if (Text_Size > 30) // 文字大小过大
                Text_Size = 30;
            if (textBuffer[0] != '\0') // 判断绘制方式及对象类名是否存在（调试）
            {
                char xyz[64];
                sprintf(xyz, " X:%.2f - Y:%.2f - Z:%.2f", Translation_Object.x, Translation_Object.y, Translation_Object.z); // 拼接坐标信息
                if (is_debug_text_all)
                {
                    if (name.compare(textBuffer) == 0) // 全词匹配
                    {
                        DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                        DrawLine(g_width / 2.0f, 0, ScreenPos.x, ScreenPos.y, line_color, line_cx);
                        DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name + xyz).c_str(), text_color, ImGui::GetFont(), Text_Size);
                    }
                }
                else
                {
                    if (name.find(textBuffer) != string::npos) // 部分匹配
                    {
                        DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                        DrawLine(g_width / 2.0f, 0, ScreenPos.x, ScreenPos.y, line_color, line_cx);
                        DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name + xyz).c_str(), text_color, ImGui::GetFont(), Text_Size);
                    }
                }
            }
            if (is_draw) // 绘制总开关
            {

            }
            // 绘制调试信息
            float distance_debug = 1.5f;
            if (is_debug)
            {
                if (!is_debug_BP && !is_debug_AI && !is_debug_approximated) // 当没有额外条件时绘制所有对象
                {
                    DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                    DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name).c_str(), text_color, ImGui::GetFont(), Text_Size);
                }
                else // 绘制指定条件的对象
                {
                    if (is_debug_approximated) // 绘制附近对象
                    {
                        if (!is_debug_BP && !is_debug_AI && Distance < distance_debug) // 绘制附近的所有对象
                        {
                            DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                            DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name).c_str(), text_color, ImGui::GetFont(), Text_Size);
                        }
                        if (is_debug_BP && name.find(u8"BP") != string::npos && Distance < distance_debug) // 绘制附近的BP对象
                        {
                            DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                            DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name).c_str(), text_color, ImGui::GetFont(), Text_Size);
                        }
                        if (is_debug_AI && name.find(u8"AI") != string::npos && Distance < distance_debug) // 绘制附近的AI对象
                        {
                            DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                            DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name).c_str(), text_color, ImGui::GetFont(), Text_Size);
                        }
                    }
                    else
                    {
                        if (is_debug_BP && name.find(u8"BP") != string::npos) // 绘制BP对象
                        {
                            DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                            DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name).c_str(), text_color, ImGui::GetFont(), Text_Size);
                        }
                        if (is_debug_AI && name.find(u8"AI") != string::npos) // 绘制AI对象
                        {
                            DrawCircle(ScreenPos.x, ScreenPos.y, Circel_Size);
                            DrawTexts(ScreenPos.x, ScreenPos.y, (string("0x") + IntToHex(i) + string(" ") + name).c_str(), text_color, ImGui::GetFont(), Text_Size);
                        }
                    }
                }
            }
        }
        if (is_debug_tp) // 重置调试传送
            is_debug_tp = false;
        if (is_debug_tp_to_me) // 重置调试传送到自身
            is_debug_tp_to_me = false;
        if (is_speed) // 加速
        {
            WriteFloat(Apawn + 0x68, speed);
        }
        else
        {
            WriteFloat(Apawn + 0x68, 1.0f);
        }
        float Yaw = ReadFloat(Acontroller + 0x288 + 0x4); // 获取自身Yaw值
        Coordinate_Telesport(my_location, Translation_My, Yaw, 10.0f, 0x12); // 坐标瞬移
    }
}
