// Copyright (c) 2026 Likeon. All Rights Reserved.

#include "UI/Modal/SigilGameModal.h"

#include "Async/Async.h"
#include "CommonButtonBase.h"
#include "CommonTextBlock.h"
#include "Components/DynamicEntryBox.h"
#include "UI/Foundation/SigilButtonBase.h"
#include "UI/Modal/SigilGameModalTypes.h"
#include "SigilUILogChannels.h"
#include "UI/SigilUITags.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(SigilGameModal)

#define LOCTEXT_NAMESPACE "SigilGameModal"

USigilGameModalWidget::USigilGameModalWidget()
{
	bIsModal = true;
}

bool USigilGameModalWidget::SetupModal(const USigilModalDefinition* ModalDefinition, FSigilModalActionResultSignature ModalActionCallback)
{
	// 容器可在上一份 Slate 释放前直接复用该实例。
	EndPendingModal();
	OnModalActionCallback = MoveTemp(ModalActionCallback);
	bSetupFailed = false;

	if (!ModalDefinition)
	{
		UE_LOG(LogSigilUI, Error, TEXT("[%s] SetupModal called with a null modal definition."), *GetName());
		bSetupFailed = true;
		return false;
	}
	if (!EntryBox_Buttons || !Text_Header || !Text_Body)
	{
		UE_LOG(LogSigilUI, Error, TEXT("[%s] modal widget is missing a bound sub-widget (EntryBox_Buttons / Text_Header / Text_Body)."), *GetName());
		bSetupFailed = true;
		return false;
	}

	EntryBox_Buttons->Reset<USigilButtonBase>([](USigilButtonBase& Button)
	{
		Button.OnClicked().Clear();
	});

	Text_Header->SetText(ModalDefinition->Header);
	Text_Body->SetText(ModalDefinition->Body);

	for (const auto& Pair : ModalDefinition->ModalActions)
	{
		TSubclassOf<USigilButtonBase> ButtonClass = !Pair.Value.ButtonType.IsNull() ? Pair.Value.ButtonType.LoadSynchronous() : nullptr;
		USigilButtonBase* Button = EntryBox_Buttons->CreateEntry<USigilButtonBase>(ButtonClass);
		if (!Button)
		{
			// CreateEntry returns null when the class failed to load, is not a USigilButtonBase, or fails the entry box's class check.
			UE_LOG(LogSigilUI, Error, TEXT("[%s] failed to create a modal button for action '%s' (button class '%s'); action skipped."),
			       *GetName(), *Pair.Key.ToString(), *Pair.Value.ButtonType.ToString());
			continue;
		}
		Button->SetTriggeringInputAction(Pair.Value.InputAction);
		Button->OnClicked().AddUObject(this, &ThisClass::CloseModal, Pair.Key);
		if (!Pair.Value.DisplayText.IsEmpty())
		{
			Button->SetButtonText(Pair.Value.DisplayText);
		}
	}

	// 无动作定义允许蓝图自行提供操作。声明了按钮却全部创建失败则必须退出。
	if (!ModalDefinition->ModalActions.IsEmpty() && EntryBox_Buttons->GetNumEntries() == 0)
	{
		bSetupFailed = true;
		return false;
	}
	OnSetupModal(ModalDefinition);
	return true;
}

void USigilGameModalWidget::NativeOnActivated()
{
	Super::NativeOnActivated();

	if (bSetupFailed)
	{
		// Setup ran before activation and failed: leave the layer immediately and complete the caller with Unknown
		// instead of sitting on the modal layer with no way to be dismissed.
		CloseModal(SigilGameModalActionTags::Unknown);
	}
}

void USigilGameModalWidget::EndPendingModal()
{
	if (!OnModalActionCallback.IsBound()) return;
	auto Callback = MoveTemp(OnModalActionCallback);
	OnModalActionCallback.Unbind();
	// 不在容器释放或复用实例的过程中重入原栈。
	AsyncTask(ENamedThreads::GameThread, [Callback = MoveTemp(Callback)]() mutable
	{
		Callback.ExecuteIfBound(SigilGameModalActionTags::Unknown);
	});
}

void USigilGameModalWidget::NativeDestruct()
{
	// 同层窗口遮盖只造成失活。外部退栈释放控件后，才终止未完成的等待。
	EndPendingModal();
	Super::NativeDestruct();
}

void USigilGameModalWidget::CloseModal(FGameplayTag ModalActionResult)
{
	// 失活时容器可能立即复用本实例，先摘下本次操作的回调。
	auto Callback = MoveTemp(OnModalActionCallback);
	OnModalActionCallback.Unbind();
	DeactivateWidget();
	Callback.ExecuteIfBound(ModalActionResult);
}

void USigilGameModalWidget::KillModal()
{
	CloseModal(SigilGameModalActionTags::Unknown);
}

#undef LOCTEXT_NAMESPACE
