import { UI_LOCALES, type UILocale } from "@/lib/locale";

/**
 * User-facing copy for API failures, per UI locale.
 *
 * `user-error.ts` owns the decision logic (what is safe to show); this module owns the
 * words. Server error `code`s are a stable contract, so the same 42 codes are mapped in
 * every locale instead of falling back to English. Keep the key sets identical: a
 * missing key silently degrades that locale back to English, and
 * `tests/i18n-messages.test.ts` asserts the parity.
 */

export type ErrorCopy = {
  generic: string;
  network: string;
  serviceUnavailable: string;
  unreachable: string;
  exportFailed: string;
  noDraft: string;
  agentBusy: string;
  agentFailed: string;
  elevateFailed: string;
  elevateTimeout: string;
  elevateInterrupted: string;
};

export const ERROR_COPY: Record<UILocale, ErrorCopy> = {
  "zh-CN": {
    generic: "操作失败，请稍后重试。",
    network: "无法连接服务，请检查网络后稍后重试。",
    serviceUnavailable: "服务暂时不可用，请稍后重试。",
    unreachable: "没能连上服务，请稍后重试；如果一直这样，刷新页面再试一次。",
    exportFailed: "导出失败，请稍后重试。",
    noDraft: "还没有可导出的优化稿，请先成功生成预览后再审稿/导出。",
    agentBusy: "舟卡暂时忙不过来，请稍后再试或重新发送。",
    agentFailed: "舟卡没能完成这次回复，请换个说法再试一次。",
    elevateFailed: "优化预览失败，请稍后重试。",
    elevateTimeout:
      "生成时间过长，请求已取消。请点「重新生成」再试一次；若反复失败，可稍后再试。",
    elevateInterrupted:
      "预览请求中断。请点「重新生成」再试；中文稿若已生成过，导出仍可用上次成功的预览。",
  },
  "zh-TW": {
    generic: "操作失敗，請稍後再試。",
    network: "無法連線到服務，請檢查網路後稍後再試。",
    serviceUnavailable: "服務暫時無法使用，請稍後再試。",
    unreachable: "無法連上服務，請稍後再試；如果一直這樣，請重新整理頁面再試一次。",
    exportFailed: "匯出失敗，請稍後再試。",
    noDraft: "還沒有可匯出的優化稿，請先成功產生預覽後再審稿／匯出。",
    agentBusy: "舟卡暫時忙不過來，請稍後再試或重新傳送。",
    agentFailed: "舟卡沒能完成這次回覆，請換個說法再試一次。",
    elevateFailed: "優化預覽失敗，請稍後再試。",
    elevateTimeout:
      "產生時間過長，請求已取消。請點「重新產生」再試一次；若反覆失敗，可稍後再試。",
    elevateInterrupted:
      "預覽請求中斷。請點「重新產生」再試；中文稿若已產生過，匯出仍可使用上次成功的預覽。",
  },
  en: {
    generic: "Operation failed. Please try again.",
    network: "Unable to connect to the server. Please check your network and try again.",
    serviceUnavailable: "Service is temporarily unavailable. Please try again later.",
    unreachable:
      "Could not reach the service. Please try again shortly or refresh the page.",
    exportFailed: "Export failed. Please try again.",
    noDraft:
      "No exportable draft yet. Please generate a preview before reviewing or exporting.",
    agentBusy: "JobCome is temporarily busy. Please try again in a moment.",
    agentFailed: "JobCome couldn't complete this reply. Please rephrase and try again.",
    elevateFailed: "Optimization preview failed. Please try again.",
    elevateTimeout:
      "Generation timed out and was cancelled. Click Regenerate to try again.",
    elevateInterrupted: "Preview request was interrupted. Click Regenerate to try again.",
  },
  ja: {
    generic: "操作に失敗しました。しばらくしてからもう一度お試しください。",
    network: "サーバーに接続できません。ネットワークを確認してもう一度お試しください。",
    serviceUnavailable:
      "サービスは一時的に利用できません。しばらくしてからもう一度お試しください。",
    unreachable:
      "サービスに接続できませんでした。しばらくしてからもう一度お試しするか、ページを再読み込みしてください。",
    exportFailed: "エクスポートに失敗しました。しばらくしてからもう一度お試しください。",
    noDraft:
      "エクスポートできる最適化版がまだありません。先にプレビューを生成してから確認・エクスポートしてください。",
    agentBusy: "ただいま混み合っています。しばらくしてからもう一度お試しください。",
    agentFailed: "返信を完了できませんでした。表現を変えてもう一度お試しください。",
    elevateFailed: "最適化プレビューの生成に失敗しました。しばらくしてからもう一度お試しください。",
    elevateTimeout:
      "生成に時間がかかりすぎたため、リクエストをキャンセルしました。「再生成」を押してもう一度お試しください。",
    elevateInterrupted:
      "プレビューのリクエストが中断されました。「再生成」を押して再試行してください。",
  },
  ko: {
    generic: "작업에 실패했습니다. 잠시 후 다시 시도해 주세요.",
    network: "서버에 연결할 수 없습니다. 네트워크를 확인한 후 다시 시도해 주세요.",
    serviceUnavailable:
      "서비스를 일시적으로 사용할 수 없습니다. 잠시 후 다시 시도해 주세요.",
    unreachable:
      "서비스에 연결하지 못했습니다. 잠시 후 다시 시도하거나 페이지를 새로 고쳐 주세요.",
    exportFailed: "내보내기에 실패했습니다. 잠시 후 다시 시도해 주세요.",
    noDraft:
      "아직 내보낼 수 있는 최적화본이 없습니다. 먼저 미리보기를 생성한 후 검토/내보내기 해 주세요.",
    agentBusy: "지금은 혼잡합니다. 잠시 후 다시 시도하거나 다시 보내 주세요.",
    agentFailed: "답변을 완료하지 못했습니다. 표현을 바꿔 다시 시도해 주세요.",
    elevateFailed: "최적화 미리보기 생성에 실패했습니다. 잠시 후 다시 시도해 주세요.",
    elevateTimeout:
      "생성 시간이 너무 길어 요청이 취소되었습니다. '다시 생성'을 눌러 다시 시도해 주세요.",
    elevateInterrupted:
      "미리보기 요청이 중단되었습니다. '다시 생성'을 눌러 다시 시도해 주세요.",
  },
  fr: {
    generic: "L'opération a échoué. Veuillez réessayer.",
    network:
      "Impossible de se connecter au serveur. Vérifiez votre réseau et réessayez.",
    serviceUnavailable: "Le service est temporairement indisponible. Réessayez plus tard.",
    unreachable:
      "Impossible d'atteindre le service. Réessayez dans un instant ou actualisez la page.",
    exportFailed: "L'export a échoué. Veuillez réessayer.",
    noDraft:
      "Aucune version optimisée à exporter. Générez d'abord un aperçu, puis relisez/exportez.",
    agentBusy: "JobCome est momentanément surchargé. Réessayez dans un instant.",
    agentFailed:
      "JobCome n'a pas pu terminer cette réponse. Reformulez et réessayez.",
    elevateFailed: "L'aperçu optimisé a échoué. Veuillez réessayer.",
    elevateTimeout:
      "La génération a pris trop de temps et a été annulée. Cliquez sur « Régénérer » pour réessayer.",
    elevateInterrupted:
      "La requête d'aperçu a été interrompue. Cliquez sur « Régénérer » pour réessayer.",
  },
  es: {
    generic: "La operación ha fallado. Inténtalo de nuevo.",
    network:
      "No se pudo conectar con el servidor. Comprueba tu red e inténtalo de nuevo.",
    serviceUnavailable:
      "El servicio no está disponible temporalmente. Inténtalo más tarde.",
    unreachable:
      "No se pudo alcanzar el servicio. Inténtalo de nuevo en un momento o actualiza la página.",
    exportFailed: "La exportación ha fallado. Inténtalo de nuevo.",
    noDraft:
      "Aún no hay una versión optimizada para exportar. Genera primero la vista previa y luego revísala/exporta.",
    agentBusy: "JobCome está ocupado en este momento. Inténtalo de nuevo en un momento.",
    agentFailed:
      "JobCome no pudo completar esta respuesta. Reformula e inténtalo de nuevo.",
    elevateFailed: "La vista previa optimizada ha fallado. Inténtalo de nuevo.",
    elevateTimeout:
      "La generación tardó demasiado y se canceló. Pulsa «Regenerar» para intentarlo de nuevo.",
    elevateInterrupted:
      "La solicitud de vista previa se interrumpió. Pulsa «Regenerar» para reintentar.",
  },
  de: {
    generic: "Der Vorgang ist fehlgeschlagen. Bitte versuche es erneut.",
    network:
      "Der Server ist nicht erreichbar. Prüfe deine Verbindung und versuche es erneut.",
    serviceUnavailable:
      "Der Dienst ist vorübergehend nicht verfügbar. Versuche es später erneut.",
    unreachable:
      "Der Dienst konnte nicht erreicht werden. Versuche es gleich noch einmal oder lade die Seite neu.",
    exportFailed: "Der Export ist fehlgeschlagen. Bitte versuche es erneut.",
    noDraft:
      "Es gibt noch keine optimierte Version zum Exportieren. Erstelle zuerst eine Vorschau und prüfe/exportiere dann.",
    agentBusy: "JobCome ist gerade ausgelastet. Versuche es gleich noch einmal.",
    agentFailed:
      "JobCome konnte diese Antwort nicht abschließen. Formuliere sie um und versuche es erneut.",
    elevateFailed: "Die optimierte Vorschau ist fehlgeschlagen. Versuche es erneut.",
    elevateTimeout:
      "Die Generierung hat zu lange gedauert und wurde abgebrochen. Klicke auf „Neu generieren“, um es erneut zu versuchen.",
    elevateInterrupted:
      "Die Vorschau-Anfrage wurde unterbrochen. Klicke auf „Neu generieren“, um es erneut zu versuchen.",
  },
};

/** Server `code` -> copy. Every locale maps the same 42 codes (parity is tested). */
export const CODE_MESSAGES: Record<UILocale, Record<string, string>> = {
  "zh-CN": {
    // Account & session
    invalid_credentials: "邮箱或密码不正确，请重新输入。",
    email_taken: "这个邮箱已经注册过了，可以直接登录或用「忘记密码」找回。",
    invalid_password: "当前密码不正确。",
    session_invalid: "登录状态已失效，请重新登录。",
    login_required: "请先登录后再继续。",
    unauthorized: "请先登录。",
    guest_required: "请先创建访客会话。",
    guest_session_required: "请先创建访客会话。",
    // Email verification & password reset
    invalid_token: "链接无效或已过期，请重新发起。",
    invalid_verification_code: "验证码不正确，请检查邮件里的 4 位数字。",
    verification_expired: "验证码已过期，请重新发送验证邮件。",
    verification_locked: "验证码输错次数过多，请重新发送验证邮件。",
    email_not_configured: "邮件服务还没配置好，暂时发不出邮件，请联系我们。",
    // Profile
    invalid_upload: "这份内容暂时没法建档，请换一个文件或多写一些内容再试。",
    forbidden: "您没有权限执行此操作。",
    profile_not_found: "档案不存在或已删除。",
    version_conflict: "档案已被更新，请刷新后重试。",
    // Resume drafts & exports
    draft_not_found: "没找到这份优化稿，请先重新生成预览。",
    export_job_not_found: "没找到这次导出任务，请重新导出一次。",
    // Jobs, applications, interviews
    job_not_found: "职位不存在或已删除。",
    application_not_found: "投递记录不存在或已删除。",
    question_not_found: "题目不存在或已删除。",
    mock_session_not_found: "模拟面试不存在或已删除。",
    mock_session_closed: "这场模拟面试已经结束了。",
    unsafe_url: "这个链接地址不被支持，请改用公开网页地址。",
    fetch_failed: "没能读取这个链接，请改为直接粘贴 JD 原文。",
    // Agent
    agent_session_not_found: "会话不存在或已删除。",
    session_not_found: "会话不存在或已删除。",
    confirmation_not_found: "没找到这条待确认的改动，可能已经处理过了。",
    confirmation_stale: "简历已更新，为避免覆盖，请让舟卡基于最新简历重新生成修改确认。",
    confirmation_superseded: "这条修改已被更新的卡片取代，请确认对话里最新一张修改卡片。",
    confirmation_processed: "这条修改已经处理，请刷新会话查看结果。",
    confirmation_unrecoverable: "旧确认缺少版本信息，请让舟卡重新生成修改确认。",
    confirmation_rejected: "这条修改已被拒绝，请让舟卡重新生成修改确认。",
    confirmation_applied: "这条修改已保存；如需撤销，请使用简历版本历史。",
    confirmation_expired: "这条确认已过期，请重新发起。",
    job_save_failed: "职位没保存成功，请稍后重试。",
    attachment_too_large: "附件太大了，请压缩图片或分几条消息发送。",
    attachment_rejected:
      "这个附件暂时发不了，舟卡只支持图片和语音，文档请用上传简历入口。",
    invalid_request: "提交的信息有误，请检查后重试。",
    // Infrastructure
    database_unavailable: "服务暂时繁忙，请稍后重试。",
    validation_error: "提交的信息有误，请检查后重试。",
  },
  "zh-TW": {
    invalid_credentials: "電子郵件或密碼不正確，請重新輸入。",
    email_taken: "這個電子郵件已經註冊過了，可以直接登入或用「忘記密碼」找回。",
    invalid_password: "目前密碼不正確。",
    session_invalid: "登入狀態已失效，請重新登入。",
    login_required: "請先登入後再繼續。",
    unauthorized: "請先登入。",
    guest_required: "請先建立訪客工作階段。",
    guest_session_required: "請先建立訪客工作階段。",
    invalid_token: "連結無效或已過期，請重新申請。",
    invalid_verification_code: "驗證碼不正確，請檢查郵件裡的 4 位數字。",
    verification_expired: "驗證碼已過期，請重新寄送驗證郵件。",
    verification_locked: "驗證碼輸入錯誤次數過多，請重新寄送驗證郵件。",
    email_not_configured: "郵件服務還沒設定好，暫時無法寄送郵件，請與我們聯絡。",
    invalid_upload: "這份內容目前無法建立檔案，請換一個檔案或多寫一些內容再試。",
    forbidden: "您沒有權限執行此操作。",
    profile_not_found: "檔案不存在或已刪除。",
    version_conflict: "檔案已被更新，請重新整理後再試。",
    draft_not_found: "找不到這份優化稿，請先重新產生預覽。",
    export_job_not_found: "找不到這次匯出任務，請重新匯出一次。",
    job_not_found: "職缺不存在或已刪除。",
    application_not_found: "投遞記錄不存在或已刪除。",
    question_not_found: "題目不存在或已刪除。",
    mock_session_not_found: "模擬面試不存在或已刪除。",
    mock_session_closed: "這場模擬面試已經結束了。",
    unsafe_url: "這個連結位址不受支援，請改用公開網頁位址。",
    fetch_failed: "無法讀取這個連結，請改為直接貼上 JD 原文。",
    agent_session_not_found: "對話不存在或已刪除。",
    session_not_found: "對話不存在或已刪除。",
    confirmation_not_found: "找不到這筆待確認的變更，可能已經處理過了。",
    confirmation_stale:
      "履歷已更新，為避免覆蓋，請讓舟卡根據最新履歷重新產生修改確認。",
    confirmation_superseded:
      "這筆修改已被更新的卡片取代，請確認對話裡最新一張修改卡片。",
    confirmation_processed: "這筆修改已經處理，請重新整理對話查看結果。",
    confirmation_unrecoverable:
      "舊確認缺少版本資訊，請讓舟卡重新產生修改確認。",
    confirmation_rejected: "這筆修改已被拒絕，請讓舟卡重新產生修改確認。",
    confirmation_applied: "這筆修改已儲存；如需復原，請使用履歷版本歷史。",
    confirmation_expired: "這筆確認已過期，請重新發起。",
    job_save_failed: "職缺沒有儲存成功，請稍後再試。",
    attachment_too_large: "附件太大了，請壓縮圖片或分成幾則訊息傳送。",
    attachment_rejected:
      "這個附件目前無法傳送，舟卡只支援圖片和語音，文件請用上傳履歷入口。",
    invalid_request: "提交的資訊有誤，請檢查後再試。",
    database_unavailable: "服務暫時繁忙，請稍後再試。",
    validation_error: "提交的資訊有誤，請檢查後再試。",
  },
  en: {
    invalid_credentials: "Incorrect email or password. Please try again.",
    email_taken:
      "This email is already registered. Please sign in or reset your password.",
    invalid_password: "Your current password is incorrect.",
    session_invalid: "Your session has expired. Please sign in again.",
    login_required: "Please sign in to continue.",
    unauthorized: "Please sign in.",
    guest_required: "Please start a guest session first.",
    guest_session_required: "Please start a guest session first.",
    invalid_token: "This link is invalid or has expired. Please request a new one.",
    invalid_verification_code:
      "Incorrect verification code. Please check the 4-digit code in your email.",
    verification_expired:
      "Verification code expired. Please resend the verification email.",
    verification_locked:
      "Too many failed attempts. Please resend the verification email.",
    email_not_configured: "Email service is not configured yet. Please contact us.",
    invalid_upload:
      "Could not build a profile from this content. Please try another file or add more detail.",
    forbidden: "You do not have permission to perform this action.",
    profile_not_found: "Profile not found or has been deleted.",
    version_conflict:
      "Your profile was updated elsewhere. Please refresh and try again.",
    draft_not_found: "Draft not found. Please regenerate the preview first.",
    export_job_not_found: "Export job not found. Please try exporting again.",
    job_not_found: "Job not found or has been deleted.",
    application_not_found: "Application record not found or has been deleted.",
    question_not_found: "Question not found or has been deleted.",
    mock_session_not_found:
      "Mock interview session not found or has been deleted.",
    mock_session_closed: "This mock interview has already ended.",
    unsafe_url: "This URL is not supported. Please use a public web page URL.",
    fetch_failed: "Could not fetch that link. Please paste the JD text directly.",
    agent_session_not_found: "Conversation not found or has been deleted.",
    session_not_found: "Conversation not found or has been deleted.",
    confirmation_not_found:
      "Pending confirmation not found — it may have already been processed.",
    confirmation_stale:
      "Your resume changed since this suggestion was made. Ask JobCome to generate a fresh confirmation.",
    confirmation_superseded:
      "This suggestion was replaced by a newer card in the chat.",
    confirmation_processed:
      "This change has already been processed. Refresh the conversation to see the result.",
    confirmation_unrecoverable:
      "This older confirmation is missing version metadata. Ask JobCome to regenerate it.",
    confirmation_rejected:
      "This change was declined. Ask JobCome to generate a new suggestion if needed.",
    confirmation_applied:
      "This change has been saved. Use Resume Version History if you want to revert.",
    confirmation_expired: "This confirmation has expired. Please try again.",
    job_save_failed: "Could not save the job. Please try again later.",
    attachment_too_large:
      "Attachment is too large. Please compress the image or split it across messages.",
    attachment_rejected:
      "This attachment type isn't supported in chat (images and audio only; use Resume Upload for documents).",
    invalid_request: "Some submitted fields are invalid. Please check and try again.",
    database_unavailable:
      "Service is temporarily busy. Please try again shortly.",
    validation_error: "Some submitted fields are invalid. Please check and try again.",
  },
  ja: {
    invalid_credentials:
      "メールアドレスまたはパスワードが正しくありません。もう一度入力してください。",
    email_taken:
      "このメールアドレスは既に登録されています。サインインするか、パスワードを再設定してください。",
    invalid_password: "現在のパスワードが正しくありません。",
    session_invalid:
      "サインインの有効期限が切れました。もう一度サインインしてください。",
    login_required: "続けるにはサインインしてください。",
    unauthorized: "サインインしてください。",
    guest_required: "先にゲストセッションを開始してください。",
    guest_session_required: "先にゲストセッションを開始してください。",
    invalid_token:
      "このリンクは無効か、有効期限が切れています。もう一度リクエストしてください。",
    invalid_verification_code:
      "確認コードが正しくありません。メールに記載の4桁の数字を確認してください。",
    verification_expired:
      "確認コードの有効期限が切れました。確認メールを再送してください。",
    verification_locked:
      "入力の失敗回数が多すぎます。確認メールを再送してください。",
    email_not_configured:
      "メール送信が未設定のため送信できません。お問い合わせください。",
    invalid_upload:
      "この内容からはプロフィールを作成できませんでした。別のファイルを使うか、内容を増やしてもう一度お試しください。",
    forbidden: "この操作を行う権限がありません。",
    profile_not_found: "プロフィールが見つからないか、削除されています。",
    version_conflict:
      "プロフィールが別の場所で更新されました。ページを再読み込みしてもう一度お試しください。",
    draft_not_found: "最適化版が見つかりません。先にプレビューを再生成してください。",
    export_job_not_found:
      "エクスポート処理が見つかりません。もう一度エクスポートしてください。",
    job_not_found: "求人が見つからないか、削除されています。",
    application_not_found: "応募記録が見つからないか、削除されています。",
    question_not_found: "質問が見つからないか、削除されています。",
    mock_session_not_found: "模擬面接が見つからないか、削除されています。",
    mock_session_closed: "この模擬面接はすでに終了しています。",
    unsafe_url:
      "このURLはサポートされていません。公開されているWebページのURLを使用してください。",
    fetch_failed:
      "リンクを読み取れませんでした。求人票の本文を直接貼り付けてください。",
    agent_session_not_found: "会話が見つからないか、削除されています。",
    session_not_found: "会話が見つからないか、削除されています。",
    confirmation_not_found:
      "確認待ちの変更が見つかりません。すでに処理された可能性があります。",
    confirmation_stale:
      "履歴書が更新されました。上書きを避けるため、最新の履歴書で変更確認を再生成してください。",
    confirmation_superseded:
      "この変更は新しいカードに置き換えられました。会話内の最新のカードを確認してください。",
    confirmation_processed:
      "この変更はすでに処理されています。会話を再読み込みして結果を確認してください。",
    confirmation_unrecoverable:
      "以前の確認にはバージョン情報がありません。変更確認を再生成してください。",
    confirmation_rejected:
      "この変更は拒否されました。必要なら変更確認を再生成してください。",
    confirmation_applied:
      "この変更は保存されました。元に戻す場合は履歴書のバージョン履歴を使用してください。",
    confirmation_expired: "この確認は期限切れです。もう一度やり直してください。",
    job_save_failed:
      "求人を保存できませんでした。しばらくしてからもう一度お試しください。",
    attachment_too_large:
      "添付ファイルが大きすぎます。画像を圧縮するか、複数のメッセージに分けて送信してください。",
    attachment_rejected:
      "この添付は送信できません。チャットで対応しているのは画像と音声のみです。書類は履歴書アップロードから送信してください。",
    invalid_request: "入力内容に誤りがあります。確認してもう一度お試しください。",
    database_unavailable:
      "サービスが混み合っています。しばらくしてからもう一度お試しください。",
    validation_error: "入力内容に誤りがあります。確認してもう一度お試しください。",
  },
  ko: {
    invalid_credentials:
      "이메일 또는 비밀번호가 올바르지 않습니다. 다시 입력해 주세요.",
    email_taken:
      "이미 등록된 이메일입니다. 로그인하거나 비밀번호를 재설정해 주세요.",
    invalid_password: "현재 비밀번호가 올바르지 않습니다.",
    session_invalid: "로그인 세션이 만료되었습니다. 다시 로그인해 주세요.",
    login_required: "계속하려면 로그인해 주세요.",
    unauthorized: "로그인해 주세요.",
    guest_required: "먼저 게스트 세션을 시작해 주세요.",
    guest_session_required: "먼저 게스트 세션을 시작해 주세요.",
    invalid_token: "링크가 유효하지 않거나 만료되었습니다. 다시 요청해 주세요.",
    invalid_verification_code:
      "인증 코드가 올바르지 않습니다. 이메일의 4자리 숫자를 확인해 주세요.",
    verification_expired:
      "인증 코드가 만료되었습니다. 인증 이메일을 다시 보내 주세요.",
    verification_locked:
      "입력 실패 횟수가 너무 많습니다. 인증 이메일을 다시 보내 주세요.",
    email_not_configured:
      "이메일 서비스가 아직 설정되지 않아 보낼 수 없습니다. 문의해 주세요.",
    invalid_upload:
      "이 내용으로는 프로필을 만들 수 없습니다. 다른 파일을 쓰거나 내용을 더 추가해 다시 시도해 주세요.",
    forbidden: "이 작업을 수행할 권한이 없습니다.",
    profile_not_found: "프로필이 없거나 삭제되었습니다.",
    version_conflict:
      "프로필이 다른 곳에서 업데이트되었습니다. 새로 고친 후 다시 시도해 주세요.",
    draft_not_found: "최적화본을 찾을 수 없습니다. 먼저 미리보기를 다시 생성해 주세요.",
    export_job_not_found: "내보내기 작업을 찾을 수 없습니다. 다시 내보내 주세요.",
    job_not_found: "채용 공고가 없거나 삭제되었습니다.",
    application_not_found: "지원 기록이 없거나 삭제되었습니다.",
    question_not_found: "질문이 없거나 삭제되었습니다.",
    mock_session_not_found: "모의 면접이 없거나 삭제되었습니다.",
    mock_session_closed: "이 모의 면접은 이미 종료되었습니다.",
    unsafe_url:
      "이 URL은 지원되지 않습니다. 공개 웹 페이지 주소를 사용해 주세요.",
    fetch_failed: "링크를 읽을 수 없습니다. JD 원문을 직접 붙여넣어 주세요.",
    agent_session_not_found: "대화가 없거나 삭제되었습니다.",
    session_not_found: "대화가 없거나 삭제되었습니다.",
    confirmation_not_found:
      "확인 대기 중인 변경을 찾을 수 없습니다. 이미 처리되었을 수 있습니다.",
    confirmation_stale:
      "이력서가 업데이트되었습니다. 덮어쓰지 않도록 최신 이력서로 변경 확인을 다시 생성해 주세요.",
    confirmation_superseded:
      "이 변경은 더 새로운 카드로 대체되었습니다. 대화에서 최신 카드를 확인해 주세요.",
    confirmation_processed:
      "이 변경은 이미 처리되었습니다. 대화를 새로 고쳐 결과를 확인해 주세요.",
    confirmation_unrecoverable:
      "이전 확인에 버전 정보가 없습니다. 변경 확인을 다시 생성해 주세요.",
    confirmation_rejected:
      "이 변경은 거절되었습니다. 필요하면 변경 확인을 다시 생성해 주세요.",
    confirmation_applied:
      "이 변경은 저장되었습니다. 되돌리려면 이력서 버전 기록을 사용해 주세요.",
    confirmation_expired: "이 확인은 만료되었습니다. 다시 시도해 주세요.",
    job_save_failed:
      "채용 공고를 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.",
    attachment_too_large:
      "첨부 파일이 너무 큽니다. 이미지를 압축하거나 여러 메시지로 나누어 보내 주세요.",
    attachment_rejected:
      "이 첨부는 보낼 수 없습니다. 채팅에서는 이미지와 음성만 지원합니다. 문서는 이력서 업로드에서 보내 주세요.",
    invalid_request: "입력한 정보에 오류가 있습니다. 확인 후 다시 시도해 주세요.",
    database_unavailable:
      "서비스가 일시적으로 혼잡합니다. 잠시 후 다시 시도해 주세요.",
    validation_error: "입력한 정보에 오류가 있습니다. 확인 후 다시 시도해 주세요.",
  },
  fr: {
    invalid_credentials:
      "Adresse e-mail ou mot de passe incorrect. Veuillez réessayer.",
    email_taken:
      "Cette adresse e-mail est déjà inscrite. Connectez-vous ou réinitialisez votre mot de passe.",
    invalid_password: "Votre mot de passe actuel est incorrect.",
    session_invalid: "Votre session a expiré. Veuillez vous reconnecter.",
    login_required: "Veuillez vous connecter pour continuer.",
    unauthorized: "Veuillez vous connecter.",
    guest_required: "Veuillez d'abord démarrer une session invité.",
    guest_session_required: "Veuillez d'abord démarrer une session invité.",
    invalid_token: "Ce lien est invalide ou a expiré. Veuillez en demander un nouveau.",
    invalid_verification_code:
      "Code de vérification incorrect. Vérifiez le code à 4 chiffres dans l'e-mail.",
    verification_expired:
      "Le code de vérification a expiré. Renvoyez l'e-mail de vérification.",
    verification_locked:
      "Trop de tentatives échouées. Renvoyez l'e-mail de vérification.",
    email_not_configured:
      "Le service e-mail n'est pas encore configuré. Veuillez nous contacter.",
    invalid_upload:
      "Impossible de créer un profil à partir de ce contenu. Essayez un autre fichier ou ajoutez des détails.",
    forbidden: "Vous n'avez pas la permission d'effectuer cette action.",
    profile_not_found: "Profil introuvable ou supprimé.",
    version_conflict:
      "Votre profil a été mis à jour ailleurs. Actualisez la page et réessayez.",
    draft_not_found:
      "Version optimisée introuvable. Régénérez d'abord l'aperçu.",
    export_job_not_found: "Tâche d'export introuvable. Relancez l'export.",
    job_not_found: "Offre introuvable ou supprimée.",
    application_not_found: "Candidature introuvable ou supprimée.",
    question_not_found: "Question introuvable ou supprimée.",
    mock_session_not_found: "Entretien simulé introuvable ou supprimé.",
    mock_session_closed: "Cet entretien simulé est déjà terminé.",
    unsafe_url:
      "Cette URL n'est pas prise en charge. Utilisez l'adresse d'une page web publique.",
    fetch_failed:
      "Impossible de lire ce lien. Collez directement le texte de l'offre.",
    agent_session_not_found: "Conversation introuvable ou supprimée.",
    session_not_found: "Conversation introuvable ou supprimée.",
    confirmation_not_found:
      "Modification en attente introuvable — elle a peut-être déjà été traitée.",
    confirmation_stale:
      "Votre CV a été mis à jour. Pour éviter d'écraser des changements, demandez une nouvelle confirmation.",
    confirmation_superseded:
      "Cette modification a été remplacée par une carte plus récente dans la conversation.",
    confirmation_processed:
      "Cette modification a déjà été traitée. Actualisez la conversation pour voir le résultat.",
    confirmation_unrecoverable:
      "Cette ancienne confirmation n'a pas d'information de version. Demandez-en une nouvelle.",
    confirmation_rejected:
      "Cette modification a été refusée. Demandez-en une nouvelle si nécessaire.",
    confirmation_applied:
      "Cette modification a été enregistrée. Utilisez l'historique des versions du CV pour revenir en arrière.",
    confirmation_expired: "Cette confirmation a expiré. Veuillez réessayer.",
    job_save_failed: "Impossible d'enregistrer l'offre. Réessayez plus tard.",
    attachment_too_large:
      "Pièce jointe trop volumineuse. Compressez l'image ou envoyez-la en plusieurs messages.",
    attachment_rejected:
      "Ce type de pièce jointe n'est pas pris en charge dans le chat (images et audio uniquement ; utilisez l'import de CV pour les documents).",
    invalid_request: "Certains champs sont invalides. Vérifiez et réessayez.",
    database_unavailable:
      "Le service est temporairement surchargé. Réessayez dans un instant.",
    validation_error: "Certains champs sont invalides. Vérifiez et réessayez.",
  },
  es: {
    invalid_credentials: "Correo o contraseña incorrectos. Inténtalo de nuevo.",
    email_taken:
      "Este correo ya está registrado. Inicia sesión o restablece tu contraseña.",
    invalid_password: "Tu contraseña actual no es correcta.",
    session_invalid: "Tu sesión ha caducado. Inicia sesión de nuevo.",
    login_required: "Inicia sesión para continuar.",
    unauthorized: "Inicia sesión.",
    guest_required: "Primero inicia una sesión de invitado.",
    guest_session_required: "Primero inicia una sesión de invitado.",
    invalid_token:
      "Este enlace no es válido o ha caducado. Solicita uno nuevo.",
    invalid_verification_code:
      "Código de verificación incorrecto. Revisa el código de 4 dígitos del correo.",
    verification_expired:
      "El código de verificación ha caducado. Reenvía el correo de verificación.",
    verification_locked:
      "Demasiados intentos fallidos. Reenvía el correo de verificación.",
    email_not_configured:
      "El servicio de correo aún no está configurado. Contacta con nosotros.",
    invalid_upload:
      "No se pudo crear un perfil con este contenido. Prueba otro archivo o añade más detalles.",
    forbidden: "No tienes permiso para realizar esta acción.",
    profile_not_found: "Perfil no encontrado o eliminado.",
    version_conflict:
      "Tu perfil se actualizó en otro lugar. Actualiza la página e inténtalo de nuevo.",
    draft_not_found:
      "No se encontró la versión optimizada. Vuelve a generar la vista previa primero.",
    export_job_not_found:
      "No se encontró la tarea de exportación. Vuelve a exportar.",
    job_not_found: "Oferta no encontrada o eliminada.",
    application_not_found: "Registro de candidatura no encontrado o eliminado.",
    question_not_found: "Pregunta no encontrada o eliminada.",
    mock_session_not_found: "Entrevista simulada no encontrada o eliminada.",
    mock_session_closed: "Esta entrevista simulada ya ha terminado.",
    unsafe_url:
      "Esta URL no es compatible. Usa la dirección de una página web pública.",
    fetch_failed:
      "No se pudo leer el enlace. Pega directamente el texto de la oferta.",
    agent_session_not_found: "Conversación no encontrada o eliminada.",
    session_not_found: "Conversación no encontrada o eliminada.",
    confirmation_not_found:
      "No se encontró el cambio pendiente; puede que ya se haya procesado.",
    confirmation_stale:
      "Tu currículum cambió. Para no sobrescribir cambios, pide una nueva confirmación.",
    confirmation_superseded:
      "Este cambio fue reemplazado por una tarjeta más reciente en la conversación.",
    confirmation_processed:
      "Este cambio ya se ha procesado. Actualiza la conversación para ver el resultado.",
    confirmation_unrecoverable:
      "Esta confirmación antigua no tiene información de versión. Pide una nueva.",
    confirmation_rejected:
      "Este cambio fue rechazado. Pide uno nuevo si lo necesitas.",
    confirmation_applied:
      "Este cambio se ha guardado. Usa el historial de versiones del currículum para revertirlo.",
    confirmation_expired: "Esta confirmación ha caducado. Inténtalo de nuevo.",
    job_save_failed: "No se pudo guardar la oferta. Inténtalo más tarde.",
    attachment_too_large:
      "El archivo adjunto es demasiado grande. Comprime la imagen o envíala en varios mensajes.",
    attachment_rejected:
      "Este tipo de archivo no se admite en el chat (solo imágenes y audio; usa la carga de currículum para documentos).",
    invalid_request: "Algunos campos no son válidos. Revísalos e inténtalo de nuevo.",
    database_unavailable:
      "El servicio está temporalmente ocupado. Inténtalo de nuevo en breve.",
    validation_error: "Algunos campos no son válidos. Revísalos e inténtalo de nuevo.",
  },
  de: {
    invalid_credentials:
      "E-Mail oder Passwort ist falsch. Bitte versuche es erneut.",
    email_taken:
      "Diese E-Mail-Adresse ist bereits registriert. Melde dich an oder setze dein Passwort zurück.",
    invalid_password: "Dein aktuelles Passwort ist falsch.",
    session_invalid: "Deine Sitzung ist abgelaufen. Bitte melde dich erneut an.",
    login_required: "Bitte melde dich an, um fortzufahren.",
    unauthorized: "Bitte melde dich an.",
    guest_required: "Starte zuerst eine Gastsitzung.",
    guest_session_required: "Starte zuerst eine Gastsitzung.",
    invalid_token:
      "Dieser Link ist ungültig oder abgelaufen. Bitte fordere einen neuen an.",
    invalid_verification_code:
      "Bestätigungscode falsch. Prüfe den 4-stelligen Code in der E-Mail.",
    verification_expired:
      "Der Bestätigungscode ist abgelaufen. Bitte sende die Bestätigungs-E-Mail erneut.",
    verification_locked:
      "Zu viele Fehlversuche. Bitte sende die Bestätigungs-E-Mail erneut.",
    email_not_configured:
      "Der E-Mail-Dienst ist noch nicht eingerichtet. Bitte kontaktiere uns.",
    invalid_upload:
      "Aus diesen Inhalten konnte kein Profil erstellt werden. Versuche eine andere Datei oder ergänze mehr Details.",
    forbidden: "Du hast keine Berechtigung für diese Aktion.",
    profile_not_found: "Profil nicht gefunden oder gelöscht.",
    version_conflict:
      "Dein Profil wurde anderswo aktualisiert. Lade die Seite neu und versuche es erneut.",
    draft_not_found:
      "Optimierte Version nicht gefunden. Erstelle zuerst die Vorschau neu.",
    export_job_not_found: "Exportauftrag nicht gefunden. Starte den Export erneut.",
    job_not_found: "Stelle nicht gefunden oder gelöscht.",
    application_not_found: "Bewerbung nicht gefunden oder gelöscht.",
    question_not_found: "Frage nicht gefunden oder gelöscht.",
    mock_session_not_found: "Probinterview nicht gefunden oder gelöscht.",
    mock_session_closed: "Dieses Probinterview ist bereits beendet.",
    unsafe_url:
      "Diese URL wird nicht unterstützt. Verwende die Adresse einer öffentlichen Webseite.",
    fetch_failed:
      "Der Link konnte nicht gelesen werden. Füge den Stellenanzeigentext direkt ein.",
    agent_session_not_found: "Unterhaltung nicht gefunden oder gelöscht.",
    session_not_found: "Unterhaltung nicht gefunden oder gelöscht.",
    confirmation_not_found:
      "Ausstehende Änderung nicht gefunden — möglicherweise wurde sie bereits verarbeitet.",
    confirmation_stale:
      "Dein Lebenslauf wurde aktualisiert. Fordere eine neue Bestätigung an, damit nichts überschrieben wird.",
    confirmation_superseded:
      "Diese Änderung wurde durch eine neuere Karte im Chat ersetzt.",
    confirmation_processed:
      "Diese Änderung wurde bereits verarbeitet. Aktualisiere den Chat, um das Ergebnis zu sehen.",
    confirmation_unrecoverable:
      "Dieser älteren Bestätigung fehlen Versionsinformationen. Fordere eine neue an.",
    confirmation_rejected:
      "Diese Änderung wurde abgelehnt. Fordere bei Bedarf eine neue an.",
    confirmation_applied:
      "Diese Änderung wurde gespeichert. Nutze den Versionsverlauf des Lebenslaufs, um sie rückgängig zu machen.",
    confirmation_expired: "Diese Bestätigung ist abgelaufen. Bitte versuche es erneut.",
    job_save_failed:
      "Die Stelle konnte nicht gespeichert werden. Versuche es später erneut.",
    attachment_too_large:
      "Der Anhang ist zu groß. Komprimiere das Bild oder sende es in mehreren Nachrichten.",
    attachment_rejected:
      "Dieser Anhang wird im Chat nicht unterstützt (nur Bilder und Audio; Dokumente über den Lebenslauf-Upload).",
    invalid_request:
      "Einige Angaben sind ungültig. Prüfe sie und versuche es erneut.",
    database_unavailable:
      "Der Dienst ist vorübergehend ausgelastet. Versuche es gleich noch einmal.",
    validation_error:
      "Einige Angaben sind ungültig. Prüfe sie und versuche es erneut.",
  },
};

/** HTTP status -> copy, used when there is no usable server message or known code. */
export const STATUS_MESSAGES: Record<UILocale, Record<number, string>> = {
  "zh-CN": {
    401: "请先登录。",
    403: "您没有权限执行此操作。",
    404: "请求的内容不存在。",
    409: "内容已被更新，请刷新后重试。",
    422: "提交的信息有误，请检查后重试。",
    429: "操作过于频繁，请稍后再试。",
  },
  "zh-TW": {
    401: "請先登入。",
    403: "您沒有權限執行此操作。",
    404: "要求的內容不存在。",
    409: "內容已被更新，請重新整理後再試。",
    422: "提交的資訊有誤，請檢查後再試。",
    429: "操作過於頻繁，請稍後再試。",
  },
  en: {
    401: "Please sign in.",
    403: "You do not have permission to perform this action.",
    404: "The requested resource was not found.",
    409: "The content was updated elsewhere. Please refresh and try again.",
    422: "Some submitted fields are invalid. Please check and try again.",
    429: "Too many requests. Please try again in a moment.",
  },
  ja: {
    401: "サインインしてください。",
    403: "この操作を行う権限がありません。",
    404: "要求された内容は存在しません。",
    409: "内容が更新されました。再読み込みしてもう一度お試しください。",
    422: "入力内容に誤りがあります。確認してもう一度お試しください。",
    429: "操作が多すぎます。しばらくしてからもう一度お試しください。",
  },
  ko: {
    401: "로그인해 주세요.",
    403: "이 작업을 수행할 권한이 없습니다.",
    404: "요청한 내용이 없습니다.",
    409: "내용이 업데이트되었습니다. 새로 고친 후 다시 시도해 주세요.",
    422: "입력한 정보에 오류가 있습니다. 확인 후 다시 시도해 주세요.",
    429: "요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.",
  },
  fr: {
    401: "Veuillez vous connecter.",
    403: "Vous n'avez pas la permission d'effectuer cette action.",
    404: "Le contenu demandé n'existe pas.",
    409: "Le contenu a été mis à jour ailleurs. Actualisez et réessayez.",
    422: "Certains champs sont invalides. Vérifiez et réessayez.",
    429: "Trop de requêtes. Réessayez dans un instant.",
  },
  es: {
    401: "Inicia sesión.",
    403: "No tienes permiso para realizar esta acción.",
    404: "El contenido solicitado no existe.",
    409: "El contenido se actualizó en otro lugar. Actualiza e inténtalo de nuevo.",
    422: "Algunos campos no son válidos. Revísalos e inténtalo de nuevo.",
    429: "Demasiadas solicitudes. Inténtalo de nuevo en un momento.",
  },
  de: {
    401: "Bitte melde dich an.",
    403: "Du hast keine Berechtigung für diese Aktion.",
    404: "Der angeforderte Inhalt existiert nicht.",
    409: "Der Inhalt wurde anderswo aktualisiert. Lade neu und versuche es erneut.",
    422: "Einige Angaben sind ungültig. Prüfe sie und versuche es erneut.",
    429: "Zu viele Anfragen. Versuche es gleich noch einmal.",
  },
};

export function normalizeLocale(locale: string | null | undefined): UILocale {
  const value = (locale ?? "").trim();
  if ((UI_LOCALES as readonly string[]).includes(value)) return value as UILocale;
  // Short or unknown Chinese variants get the simplified copy rather than English.
  if (/^zh\b|^zh-/i.test(value)) return "zh-CN";
  return "en";
}

export function errorCopy(locale: string | null | undefined): ErrorCopy {
  return ERROR_COPY[normalizeLocale(locale)];
}

export function codeMessage(
  locale: string | null | undefined,
  code: string,
): string | undefined {
  const resolved = normalizeLocale(locale);
  return CODE_MESSAGES[resolved][code] ?? CODE_MESSAGES.en[code];
}

export function statusMessage(
  locale: string | null | undefined,
  status: number,
): string | undefined {
  const resolved = normalizeLocale(locale);
  return STATUS_MESSAGES[resolved][status] ?? STATUS_MESSAGES.en[status];
}
