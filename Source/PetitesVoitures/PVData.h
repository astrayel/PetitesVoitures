#pragma once

#include "JsonObjectConverter.h"

/** Fiches décrites en JSON sous Content/<Dossier>/<id>.json : circuits, voitures. Un champ absent garde sa valeur par défaut. */
namespace PVData
{
	/** Identifiants disponibles, triés. */
	TArray<FName> List(const TCHAR* Folder);

	bool Read(const TCHAR* Folder, FName Id, FString& Out);
	void ReportError(const TCHAR* Folder, FName Id, const FString& Error);

	template <typename T>
	bool Load(const TCHAR* Folder, FName Id, T& Out)
	{
		FString Text;
		FText Error;
		if (!Read(Folder, Id, Text) || !FJsonObjectConverter::JsonObjectStringToUStruct(Text, &Out, 0, 0, false, &Error))
		{
			ReportError(Folder, Id, Error.ToString());
			return false;
		}
		return true;
	}
}
