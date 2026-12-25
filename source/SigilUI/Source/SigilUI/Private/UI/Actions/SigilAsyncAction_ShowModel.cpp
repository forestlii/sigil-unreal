// Copyright (c) 2026 Likeon. All Rights Reserved.

#include "UI/Actions/SigilAsyncAction_ShowModel.h"
#include "SigilUISettings.h"
#include "Engine/GameInstance.h"
#include "UI/SigilGameUIFunctionLibrary.h"
#include "UI/SigilGameUILayout.h"
#include "UI/SigilUITags.h"
#include "SigilUILogChannels.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(SigilAsyncAction_ShowModel)

USigilAsyncAction_ShowModel::USigilAsyncAction_ShowModel(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
}

USigilAsyncAction_ShowModel* USigilAsyncAction_ShowModel::ShowModal(UObject* InWorldContextObject, TSoftClassPtr<USigilModalDefinition> ModalDefinition)
{
	if (ModalDefinition.IsNull())
	{
		return nullptr;
	}

	// A non-null but stale soft path can fail to load; never dereference the soft pointer without checking the loaded class.
	UClass* ModalDefinitionClass = ModalDefinition.LoadSynchronous();
	if (ModalDefinitionClass == nullptr)
	{
		UE_LOG(LogSigilUI, Error, TEXT("ShowModal: failed to load modal definition class '%s'."), *ModalDefinition.ToString());
		return nullptr;
	}

	const USigilModalDefinition* Modal = ModalDefinitionClass->GetDefaultObject<USigilModalDefinition>();
	if (Modal == nullptr)
		return nullptr;

	if (Modal->ModalWidget.IsNull())
		return nullptr;

	const TSubclassOf<USigilGameModalWidget> ModalWidgetClass = Modal->ModalWidget.LoadSynchronous();
	if (ModalWidgetClass == nullptr)
	{
		UE_LOG(LogSigilUI, Error, TEXT("ShowModal: failed to load modal widget class '%s' referenced by '%s'."), *Modal->ModalWidget.ToString(), *ModalDefinitionClass->GetName());
		return nullptr;
	}

	USigilAsyncAction_ShowModel* Action = NewObject<USigilAsyncAction_ShowModel>();
	Action->ModalWidgetClass = ModalWidgetClass;
	Action->WorldContextObject = InWorldContextObject;
	Action->ModalDefinition = Modal;
	Action->RegisterWithGameInstance(InWorldContextObject);

	return Action;
}

void USigilAsyncAction_ShowModel::Activate()
{
	if (bFinished || CurrentModal.IsValid()) return;
	if (WorldContextObject && !TargetPlayerController)
	{
		if (UUserWidget* UserWidget = Cast<UUserWidget>(WorldContextObject))
		{
			TargetPlayerController = UserWidget->GetOwningPlayer<APlayerController>();
		}
		else if (APlayerController* PC = Cast<APlayerController>(WorldContextObject))
		{
			TargetPlayerController = PC;
		}
		else if (UWorld* World = WorldContextObject->GetWorld())
		{
			if (UGameInstance* GameInstance = World->GetGameInstance<UGameInstance>())
			{
				TargetPlayerController = GameInstance->GetPrimaryPlayerController(false);
			}
		}
	}

	if (TargetPlayerController)
	{
		if (USigilGameUILayout* Layout = USigilGameUIFunctionLibrary::GetGameUILayoutForPlayer(TargetPlayerController))
		{
			FSigilModalActionResultSignature ResultCallback = FSigilModalActionResultSignature::CreateUObject(this, &USigilAsyncAction_ShowModel::HandleModalAction);
			const USigilModalDefinition* TempDescriptor = ModalDefinition;
			auto* Pushed = Layout->PushWidgetToLayerStack<USigilGameModalWidget>(SigilGameUILayerTags::Modal, ModalWidgetClass, [this, TempDescriptor, ResultCallback](USigilGameModalWidget& ModalInstance)
			{
				CurrentModal = &ModalInstance;
				ModalInstance.SetupModal(TempDescriptor, ResultCallback);
			});
			if (Pushed) return;
		}
	}

	// 弹窗未能入栈时，也必须结束等待。
	HandleModalAction(SigilGameModalActionTags::Unknown);
}


void USigilAsyncAction_ShowModel::Cancel()
{
	if (bFinished) return;
	bFinished = true;
	auto* Modal = CurrentModal.Get();
	CurrentModal.Reset();
	// 只有仍然绑定本次任务的弹窗才能撤回，避免误关被复用的实例。
	if (Modal && Modal->OnModalActionCallback.IsBoundToObject(this))
	{
		Modal->OnModalActionCallback.Unbind();
		if (!Modal->IsActivated())
		{
			if (auto* Layout = USigilGameUIFunctionLibrary::GetGameUILayoutForPlayer(TargetPlayerController))
			{
				if (auto* Layer = Layout->GetLayerWidget(SigilGameUILayerTags::Modal);
					Layer && Layer->GetWidgetList().Contains(Modal)) Layer->RemoveWidget(*Modal);
			}
		}
		else Modal->KillModal();
	}
	Super::Cancel();
}

void USigilAsyncAction_ShowModel::HandleModalAction(FGameplayTag ModalActionTag)
{
	if (bFinished) return;
	bFinished = true;
	CurrentModal.Reset();
	OnModalAction.Broadcast(ModalActionTag);
	SetReadyToDestroy();
}
