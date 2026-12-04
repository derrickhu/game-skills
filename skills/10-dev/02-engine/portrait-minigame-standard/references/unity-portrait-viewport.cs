// Reference implementation: Unity / Tuanjie 9:16 Portrait Minigame Viewport Standard
// Proven across code_3 & code_4 (verified on 16:9 widescreen, 9:16 portrait, and 20:9 tall phone).
using System.Reflection;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace StudioStandard
{
    public static class PortraitViewport
    {
        public const float DesignW = 1080f;
        public const float DesignH = 1920f;
        public const float DesignAspect = DesignW / DesignH; // 0.5625

        public static Canvas Canvas { get; private set; }
        public static RectTransform PhoneRoot { get; private set; }
        public static RectTransform FloatLayer { get; private set; }
        public static Vector3 CamBasePos { get; private set; }

        static RectTransform _canvasRt;
        static CanvasScaler _scaler;
        static Camera _bgClearCam;
        static Camera _mainCam;
        static float _designWorldHalfWidth = 4.16f;
        static float _designCamY = 0f;
        static Vector2Int _lastCamScreen;
        static Vector2 _lastCanvasSize;
        static Rect _lastSafeArea;

        public static bool TallScreen =>
            Screen.height / Mathf.Max(1f, Screen.width) > (DesignH / DesignW) + 0.02f;

        /// <summary>宽屏（>9:16）自动居中 Pillarbox 为严格 9:16；竖屏与超长全面屏铺满全屏。</summary>
        public static Rect CameraViewport()
        {
            float winAspect = Screen.width / Mathf.Max(1f, Screen.height);
            if (winAspect > DesignAspect + 0.002f)
            {
                float w = DesignAspect / winAspect;
                return new Rect((1f - w) * 0.5f, 0f, w, 1f);
            }
            return new Rect(0f, 0f, 1f, 1f);
        }

        public static Camera Init(Transform host, float worldHalfWidth, float camCenterY, Color worldBgColor)
        {
            _designWorldHalfWidth = worldHalfWidth;
            _designCamY = camCenterY;

            foreach (var c in Object.FindObjectsOfType<Camera>())
                c.gameObject.SetActive(false);

            // 1. 底层清屏相机：防止宽屏左右桌面边出现渲染残影
            var clearGo = new GameObject("DesktopClearCamera");
            clearGo.transform.SetParent(host, false);
            _bgClearCam = clearGo.AddComponent<Camera>();
            _bgClearCam.clearFlags = CameraClearFlags.SolidColor;
            _bgClearCam.backgroundColor = new Color(0.06f, 0.07f, 0.08f, 1f);
            _bgClearCam.cullingMask = 0;
            _bgClearCam.depth = -100;

            // 2. 主正交竖屏相机
            var camGo = new GameObject("MainCamera");
            camGo.transform.SetParent(host, false);
            camGo.tag = "MainCamera";
            _mainCam = camGo.AddComponent<Camera>();
            _mainCam.orthographic = true;
            _mainCam.clearFlags = CameraClearFlags.SolidColor;
            _mainCam.backgroundColor = worldBgColor;
            _mainCam.nearClipPlane = -50f;
            _mainCam.farClipPlane = 50f;
            _mainCam.depth = 10;
            camGo.AddComponent<AudioListener>();

            // 3. EventSystem
            if (Object.FindObjectOfType<EventSystem>() == null)
            {
                var esGo = new GameObject("EventSystem");
                esGo.transform.SetParent(host, false);
                esGo.AddComponent<EventSystem>();
                esGo.AddComponent<StandaloneInputModule>();
            }

            // 4. Overlay Canvas + 居中 1080×1920 Phone 容器（RectMask2D 裁切溢出）
            var cGo = new GameObject("UiCanvas");
            cGo.transform.SetParent(host, false);
            Canvas = cGo.AddComponent<Canvas>();
            Canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            Canvas.sortingOrder = 100;
            _scaler = cGo.AddComponent<CanvasScaler>();
            _scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            _scaler.referenceResolution = new Vector2(DesignW, DesignH);
            _scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            _scaler.matchWidthOrHeight = 0.5f;
            cGo.AddComponent<GraphicRaycaster>();
            _canvasRt = (RectTransform)cGo.transform;

            var phoneGo = new GameObject("Phone", typeof(RectTransform), typeof(RectMask2D));
            phoneGo.transform.SetParent(_canvasRt, false);
            PhoneRoot = (RectTransform)phoneGo.transform;
            PhoneRoot.anchorMin = PhoneRoot.anchorMax = new Vector2(0.5f, 0.5f);
            PhoneRoot.pivot = new Vector2(0.5f, 0.5f);
            PhoneRoot.sizeDelta = new Vector2(DesignW, DesignH);

            var flGo = new GameObject("FloatLayer", typeof(RectTransform));
            flGo.transform.SetParent(PhoneRoot, false);
            FloatLayer = (RectTransform)flGo.transform;
            FloatLayer.anchorMin = Vector2.zero;
            FloatLayer.anchorMax = Vector2.one;
            FloatLayer.offsetMin = FloatLayer.offsetMax = Vector2.zero;

            _lastCamScreen = Vector2Int.zero;
            _lastCanvasSize = Vector2.zero;
            _lastSafeArea = Rect.zero;
            ApplyFit(true);
            return _mainCam;
        }

        /// <summary>在 Update / LateUpdate 中调用；FitPhone 追踪 canvasRt.rect.size 彻底防首帧双重缩放。</summary>
        public static bool ApplyFit(bool force = false)
        {
            if (_mainCam == null || PhoneRoot == null || _canvasRt == null) return false;
            bool camChanged = FitCamera(force);
            FitPhone(force);
            return camChanged;
        }

        static bool FitCamera(bool force)
        {
            var cur = new Vector2Int(Screen.width, Screen.height);
            if (!force && cur == _lastCamScreen) return false;
            _lastCamScreen = cur;

            Rect vp = CameraViewport();
            _mainCam.rect = vp;
            float vw = Mathf.Max(1f, vp.width * Screen.width);
            float vh = Mathf.Max(1f, vp.height * Screen.height);
            float actualAspect = vw / vh;
            float designOrtho = _designWorldHalfWidth / DesignAspect;
            float ortho = _designWorldHalfWidth / Mathf.Max(0.25f, actualAspect);
            _mainCam.orthographicSize = ortho;
            float extraHalfH = Mathf.Max(0f, ortho - designOrtho);
            CamBasePos = new Vector3(0f, _designCamY + extraHalfH * 0.18f, -10f);
            _mainCam.transform.localPosition = CamBasePos;
            return true;
        }

        static void FitPhone(bool force)
        {
            bool tall = TallScreen;
            float match = tall ? 0f : 0.5f;
            if (!Mathf.Approximately(_scaler.matchWidthOrHeight, match))
            {
                _scaler.matchWidthOrHeight = match;
                typeof(CanvasScaler).GetMethod("Handle", BindingFlags.Instance | BindingFlags.NonPublic)
                    ?.Invoke(_scaler, null);
                Canvas.ForceUpdateCanvases();
                force = true;
            }

            Vector2 canvasSize = _canvasRt.rect.size;
            if (canvasSize.x < 1f || canvasSize.y < 1f) return;
            Rect sa = Screen.safeArea;
            if (!force && canvasSize == _lastCanvasSize && sa == _lastSafeArea) return;
            _lastCanvasSize = canvasSize;
            _lastSafeArea = sa;

            if (!tall)
            {
                var mid = new Vector2(0.5f, 0.5f);
                PhoneRoot.anchorMin = PhoneRoot.anchorMax = mid;
                PhoneRoot.pivot = mid;
                PhoneRoot.sizeDelta = new Vector2(DesignW, DesignH);
                PhoneRoot.anchoredPosition = Vector2.zero;
                float scale = Mathf.Min(canvasSize.x / DesignW, canvasSize.y / DesignH);
                PhoneRoot.localScale = new Vector3(scale, scale, 1f);
            }
            else
            {
                float l = Mathf.Clamp(sa.x * canvasSize.x / Mathf.Max(1f, Screen.width), 0f, canvasSize.x * 0.15f);
                float b = Mathf.Clamp(sa.y * canvasSize.y / Mathf.Max(1f, Screen.height), 0f, canvasSize.y * 0.10f);
                float r = Mathf.Clamp((Screen.width - sa.xMax) * canvasSize.x / Mathf.Max(1f, Screen.width), 0f, canvasSize.x * 0.15f);
                float t = Mathf.Clamp((Screen.height - sa.yMax) * canvasSize.y / Mathf.Max(1f, Screen.height), 0f, canvasSize.y * 0.12f);

                PhoneRoot.anchorMin = Vector2.zero;
                PhoneRoot.anchorMax = Vector2.one;
                PhoneRoot.pivot = new Vector2(0.5f, 0.5f);
                PhoneRoot.localScale = Vector3.one;
                PhoneRoot.anchoredPosition = Vector2.zero;
                PhoneRoot.offsetMin = new Vector2(l, b);
                PhoneRoot.offsetMax = new Vector2(-r, -t);
            }
        }
    }
}
