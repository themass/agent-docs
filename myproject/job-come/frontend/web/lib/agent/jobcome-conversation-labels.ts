import type { AgentConversationLabels } from "@/lib/agent-ui-kit/conversation/types";

/**
 * A minimal, structurally-compatible slice of next-intl's translator: the label
 * builder only needs string lookup and ICU interpolation. Keeping the dependency
 * this narrow means the builder stays usable outside a React tree (tests, stories).
 */
export type ConversationTranslator = (
  key: string,
  values?: Record<string, string | number>,
) => string;

/**
 * Builds the JobCome conversation labels for one locale from the message catalog.
 *
 * The strings used to live in a module-level Chinese constant. A module-level
 * constant cannot follow the active locale, so every visible label here is now a
 * catalog lookup; the Chinese copy in `messages/zh-CN.json` is byte-identical to
 * what the constant used to hold.
 */
export function jobComeConversationLabels(t: ConversationTranslator): AgentConversationLabels {
  const formatDurationWith = (prefix: string) => (ms?: number | null): string | null => {
    if (!ms || ms < 1000) return null;
    const total = Math.round(ms / 1000);
    const minutes = Math.floor(total / 60);
    const seconds = total % 60;
    return minutes > 0
      ? t(`${prefix}.durationMinutes`, { minutes, seconds: String(seconds).padStart(2, "0") })
      : t(`${prefix}.durationSeconds`, { seconds });
  };
  return {
    focusPrefix: t("focusPrefix"),
    queue: {
      title: t("queue.title"),
      hintBusy: t("queue.hintBusy"),
      hintIdle: t("queue.hintIdle"),
      priorityTitle: (count) => t("queue.priorityTitle", { count }),
      priorityClear: t("queue.priorityClear"),
      priorityHint: t("queue.priorityHint"),
      dragHandleTitle: t("queue.dragHandleTitle"),
      runNowTitle: (busy) => (busy ? t("queue.runNowTitleBusy") : t("queue.runNowTitleIdle")),
      runNowAria: (busy) => (busy ? t("queue.runNowAriaBusy") : t("queue.runNowAriaIdle")),
      editTitle: t("queue.editTitle"),
      editAria: t("queue.editAria"),
      removeTitle: t("queue.removeTitle"),
      removeAria: t("queue.removeAria"),
      saveEditTitle: t("queue.saveEditTitle"),
      saveEditAria: t("queue.saveEditAria"),
      cancelEditTitle: t("queue.cancelEditTitle"),
      cancelEditAria: t("queue.cancelEditAria"),
    },
    wait: {
      title: (position) => t("wait.title", { position }),
      positionAhead: (ahead) => t("wait.positionAhead", { ahead }),
      positionNext: t("wait.positionNext"),
      body: (seconds) => t("wait.body", { seconds }),
    },
    composer: {
      placeholderDefault: t("composer.placeholderDefault"),
      placeholderBusy: t("composer.placeholderBusy"),
      placeholderListening: t("composer.placeholderListening"),
      dropOverlay: t("composer.dropOverlay"),
      removeAttachmentAria: t("composer.removeAttachmentAria"),
      voiceClipLabel: t("composer.voiceClipLabel"),
      voiceClipSizeLabel: t("composer.voiceClipSizeLabel"),
      cameraShotLabel: t("composer.cameraShotLabel"),
      cameraShotSizeLabel: t("composer.cameraShotSizeLabel"),
      micMissing: t("composer.micMissing"),
      micDenied: t("composer.micDenied"),
      speechUnsupported: t("composer.speechUnsupported"),
      speechStartFailed: t("composer.speechStartFailed"),
      attachMenuTitle: t("composer.attachMenuTitle"),
      attachImage: t("composer.attachImage"),
      attachFile: t("composer.attachFile"),
      attachPasteHint: t("composer.attachPasteHint"),
      cameraTitle: t("composer.cameraTitle"),
      voiceUiBarTitle: t("composer.voiceUiBarTitle"),
      voiceUiOrbTitle: t("composer.voiceUiOrbTitle"),
      voiceStopTitle: t("composer.voiceStopTitle"),
      voiceStartTitle: t("composer.voiceStartTitle"),
      voiceUnsupportedTitle: t("composer.voiceUnsupportedTitle"),
      voiceUnsupportedAria: t("composer.voiceUnsupportedAria"),
      sendTitle: t("composer.sendTitle"),
      sendAria: t("composer.sendAria"),
      stopTitle: t("composer.stopTitle"),
      stopAria: t("composer.stopAria"),
      footerHint: (contextPercent) => t("composer.footerHint", { contextPercent }),
      voiceOrbIdleHint: t("composer.voiceOrbIdleHint"),
      voiceOrbDragHint: t("composer.voiceOrbDragHint"),
      voiceOrbCancel: t("composer.voiceOrbCancel"),
      voiceOrbFinish: t("composer.voiceOrbFinish"),
      tokenMeterCloseAria: t("composer.tokenMeterCloseAria"),
      attachmentTooLarge: (label, sizeMb, limitMb) =>
        t("composer.attachmentTooLarge", { label, size: sizeMb, limit: limitMb }),
      attachmentTotalTooLarge: (limitMb) =>
        t("composer.attachmentTotalTooLarge", { limit: limitMb }),
      speechPermissionDenied: t("composer.speechPermissionDenied"),
      speechNoMic: t("composer.speechNoMic"),
      speechNetwork: t("composer.speechNetwork"),
      speechFailed: (code) => t("composer.speechFailed", { code }),
      voiceOrbDialogAria: t("composer.voiceOrbDialogAria"),
      voiceOrbDragTitle: t("composer.voiceOrbDragTitle"),
      voiceOrbListening: t("composer.voiceOrbListening"),
      camera: {
        panelTitle: t("composer.camera.panelTitle"),
        dragPanelTitle: t("composer.camera.dragPanelTitle"),
        closeAria: t("composer.camera.closeAria"),
        unsupported: t("composer.camera.unsupported"),
        blockedFallback: t("composer.camera.blockedFallback"),
        permissionDenied: t("composer.camera.permissionDenied"),
        notFound: t("composer.camera.notFound"),
        inUse: t("composer.camera.inUse"),
        unsupportedSettings: t("composer.camera.unsupportedSettings"),
        retry: t("composer.camera.retry"),
        previewAlt: t("composer.camera.previewAlt"),
        retake: t("composer.camera.retake"),
        useThisShot: t("composer.camera.useThisShot"),
        opening: t("composer.camera.opening"),
        preparingPreview: t("composer.camera.preparingPreview"),
        flip: t("composer.camera.flip"),
        shutterAria: t("composer.camera.shutterAria"),
        captureFailed: t("composer.camera.captureFailed"),
      },
      voiceCard: {
        uploadFailed: t("composer.voiceCard.uploadFailed"),
        noTranscript: t("composer.voiceCard.noTranscript"),
        removeAria: t("composer.voiceCard.removeAria"),
        formatDuration: formatDurationWith("composer.voiceCard"),
      },
      voiceCaptureBar: {
        listening: t("composer.voiceCaptureBar.listening"),
        waitingForSpeech: t("composer.voiceCaptureBar.waitingForSpeech"),
        autoStopHint: t("composer.voiceCaptureBar.autoStopHint"),
        cancel: t("composer.voiceCaptureBar.cancel"),
        finish: t("composer.voiceCaptureBar.finish"),
      },
      imageViewer: {
        zoomAria: t("composer.imageViewer.zoomAria"),
        closeAria: t("composer.imageViewer.closeAria"),
      },
      audioPlayer: {
        play: t("composer.audioPlayer.play"),
        pause: t("composer.audioPlayer.pause"),
        progressAria: t("composer.audioPlayer.progressAria"),
      },
    },
    thread: {
      emptyTitle: t("thread.emptyTitle"),
      emptyHint: t("thread.emptyHint"),
      retryLabel: t("thread.retryLabel"),
      thinkingLabel: t("thread.thinkingLabel"),
      toolsRunning: (n) => t("thread.toolsRunning", { count: n }),
      stepsDone: (n) => t("thread.stepsDone", { count: n }),
      stepsFailed: (n) => t("thread.stepsFailed", { count: n }),
      expand: t("thread.expand"),
      collapse: t("thread.collapse"),
      confirmTitle: t("thread.confirmTitle"),
      editFieldAria: (path) => t("thread.editFieldAria", { path }),
      confirmEditableHint: t("thread.confirmEditableHint"),
      invalidJsonError: t("thread.invalidJsonError"),
      confirmPendingHint: t("thread.confirmPendingHint"),
      confirmApprove: t("thread.confirmApprove"),
      confirmReject: t("thread.confirmReject"),
      confirmApplied: t("thread.confirmApplied"),
      confirmAppliedDetail: t("thread.confirmAppliedDetail"),
      confirmSaving: t("thread.confirmSaving"),
      confirmRejected: t("thread.confirmRejected"),
      confirmSuperseded: t("thread.confirmSuperseded"),
      subagentRunning: t("thread.subagentRunning"),
      subagentDone: t("thread.subagentDone"),
      toolWaiting: t("thread.toolWaiting"),
      planTodos: {
        sectionTitle: t("thread.planTodos.sectionTitle"),
        defaultTaskLabel: t("thread.planTodos.defaultTaskLabel"),
      },
      fileAttachmentFallback: t("thread.fileAttachmentFallback"),
      userAttachments: {
        imageViewer: {
          zoomAria: t("thread.userAttachments.imageViewer.zoomAria"),
          closeAria: t("thread.userAttachments.imageViewer.closeAria"),
        },
        voiceCard: {
          uploadFailed: t("thread.userAttachments.voiceCard.uploadFailed"),
          noTranscript: t("thread.userAttachments.voiceCard.noTranscript"),
          removeAria: t("thread.userAttachments.voiceCard.removeAria"),
          formatDuration: formatDurationWith("thread.userAttachments.voiceCard"),
        },
        audioPlayer: {
          play: t("thread.userAttachments.audioPlayer.play"),
          pause: t("thread.userAttachments.audioPlayer.pause"),
          progressAria: t("thread.userAttachments.audioPlayer.progressAria"),
        },
      },
    },
  };
}
