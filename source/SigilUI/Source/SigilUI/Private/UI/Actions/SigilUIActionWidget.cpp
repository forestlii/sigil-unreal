// Copyright (c) 2026 Likeon. All Rights Reserved.


#include "UI/Actions/SigilUIActionWidget.h"

#include "SigilUILogChannels.h"
#include "Input/CommonUIInputTypes.h"
#include "UI/SigilUITags.h"
#include "UI/Actions/SigilAsyncAction_ShowModel.h"
#include "UI/Actions/SigilUIActionFactory.h"

void USigilUIActionWidget::SetAssociatedData(UObject* Data)
{
	// 绑定新的条目时旧操作和确认结果失效。
	if (!Data || AssociatedData.Get() != Data)
	{
		AssociatedData = Data;
		UnregisterActions();
	}
}

void USigilUIActionWidget::RegisterActions()
{
	if (!AssociatedData.IsValid())
	{
		return;
	}

	if (!IsValid(ActionFactory))
	{
		return;
	}

	UnregisterActions();
	const auto Source = AssociatedData;
	const auto Expected = BindingGeneration;
	if (!Source.IsValid() || !IsValid(ActionFactory)) return;
	TArray<USigilUIAction*> Actions = ActionFactory->FindAvailableUIActionsForData(Source.Get());
	for (const USigilUIAction* Action : Actions)
	{
		if (!Source.IsValid() || BindingGeneration != Expected) return;
		if (!IsValid(Action) || !Action->CanInvoke(Source.Get(), GetOwningPlayer())) continue;
		if (!Source.IsValid() || !IsValid(Action) || BindingGeneration != Expected) return;
		FBindUIActionArgs BindArgs(Action->GetInputActionData(), Action->GetShouldDisplayInActionBar(),
			FSimpleDelegate::CreateWeakLambda(this, [this, Expected, WeakAction = MakeWeakObjectPtr(Action)]()
			{
				if (Expected == BindingGeneration && WeakAction.IsValid()) HandleUIAction(WeakAction.Get());
			}));
		ActionBindings.Add(RegisterUIActionBinding(BindArgs));
	}
}

void USigilUIActionWidget::RegisterActionsWithFactory(TSoftObjectPtr<USigilUIActionFactory> InActionFactory)
{
	if (InActionFactory.IsNull())
	{
		UE_LOG(LogSigilUI, Warning, TEXT("Passed invalid action factory!"))
		return;
	}

	USigilUIActionFactory* Factory = InActionFactory.LoadSynchronous();

	if (Factory == nullptr)
	{
		UE_LOG(LogSigilUI, Warning, TEXT("Failed to load action factory!"))
		return;
	}

	ActionFactory = Factory;

	RegisterActions();
}

void USigilUIActionWidget::UnregisterActions()
{
	++BindingGeneration;
	for (FUIActionBindingHandle& ActionBinding : ActionBindings)
	{
		ActionBinding.Unregister();
	}

	ActionBindings.Empty();
	CancelAction();
}

void USigilUIActionWidget::CancelAction()
{
	// 先清掉成员，关闭弹窗期间触发的回调可以安全发起下一次操作。
	auto* Pending = ModalTask.Get();
	ModalTask = nullptr;
	CurrentAction = nullptr;
	if (Pending)
	{
		Pending->OnModalAction.RemoveDynamic(this, &ThisClass::HandleModalAction);
		Pending->Cancel();
	}
}

#if WITH_EDITOR
const FText USigilUIActionWidget::GetPaletteCategory()
{
	return FText::FromString(TEXT("Generic UI"));
}
#endif

void USigilUIActionWidget::InvokeIfCurrent(const USigilUIAction* Action)
{
	const uint64 Expected = BindingGeneration;
	const auto Source = AssociatedData;
	const auto Owner = MakeWeakObjectPtr(GetOwningPlayer());
	if (!IsValid(Action) || !Source.IsValid() || !Action->CanInvoke(Source.Get(), Owner.Get())) return;
	if (Expected == BindingGeneration && Source.IsValid() && IsValid(Action) && Owner.Get() == GetOwningPlayer())
	{
		Action->InvokeAction(Source.Get(), Owner.Get());
	}
}

void USigilUIActionWidget::HandleUIAction(const USigilUIAction* Action)
{
	if (ModalTask || !AssociatedData.IsValid() || !IsValid(Action)) return;
	if (!Action->GetRequiresConfirmation())
	{
		InvokeIfCurrent(Action);
		return;
	}

	const uint64 Expected = BindingGeneration;
	auto* Pending = USigilAsyncAction_ShowModel::ShowModal(this, Action->GetConfirmationModalClass());
	if (!Pending)
	{
		UE_LOG(LogSigilUI, Warning, TEXT("[%s] Missing confirmation UI for '%s', did not invoke action."), *GetName(), *Action->GetActionID().ToString());
		return;
	}
	if (Expected != BindingGeneration || !AssociatedData.IsValid() || ModalTask)
	{
		Pending->Cancel();
		return;
	}
	CurrentAction = Action;
	ModalTask = Pending;
	Pending->OnModalAction.AddDynamic(this, &ThisClass::HandleModalAction);
	Pending->Activate();
}

void USigilUIActionWidget::HandleModalAction(FGameplayTag ActionTag)
{
	const auto* Action = CurrentAction.Get();
	if (ModalTask) ModalTask->OnModalAction.RemoveDynamic(this, &ThisClass::HandleModalAction);
	ModalTask = nullptr;
	CurrentAction = nullptr;
	if (ActionTag == SigilGameModalActionTags::Yes || ActionTag == SigilGameModalActionTags::Ok)
	{
		InvokeIfCurrent(Action);
	}
}
