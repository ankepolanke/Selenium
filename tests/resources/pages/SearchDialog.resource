*** Settings ***
Documentation       Page Object: okno wyszukiwania globalnego („Search”) w widoku pojazdu.
Resource            ../common.resource


*** Variables ***
${SEARCH_MODAL_ID}              globalSearchModal
${SEARCH_INPUT}                 css:#globalSearchModal #globalSearchInput
${SEARCH_BUTTON}                css:#globalSearchModal button[onclick='performGlobalSearch()']
${SEARCH_AUTO_CHECK}            css:#globalSearchModal #globalSearchAutoSearchCheck
${SEARCH_CASE_CHECK}            css:#globalSearchModal #globalSearchCaseSensitiveCheck
${SEARCH_RESULTS}               css:#globalSearchModalResults
${SEARCH_RESULT_ITEMS}          css:#globalSearchModalResults div.row[onclick]


*** Keywords ***
Search Dialog Should Be Open
    Wait Until Modal Is Open    ${SEARCH_MODAL_ID}
    Element Should Be Visible    ${SEARCH_INPUT}

Disable Case Sensitive And Incremental Search
    [Documentation]    Wyszukiwanie bez rozróżniania wielkości liter; wyłączenie wyszukiwania przyrostowego
    ...    pozwala jednoznacznie zsynchronizować test z jednym żądaniem /Vehicle/SearchRecords.
    # Odczyt stanu zamiast Run Keyword And Return Status: nieudana asercja uruchamiała zrzut ekranu SeleniumLibrary.
    ${incremental}=    Get WebElement    ${SEARCH_AUTO_CHECK}
    IF    ${incremental.is_selected()}    Click Element    ${SEARCH_AUTO_CHECK}
    ${case_sensitive}=    Get WebElement    ${SEARCH_CASE_CHECK}
    IF    ${case_sensitive.is_selected()}    Click Element    ${SEARCH_CASE_CHECK}
    Wait For Ajax To Finish
    Checkbox Should Not Be Selected    ${SEARCH_AUTO_CHECK}
    Checkbox Should Not Be Selected    ${SEARCH_CASE_CHECK}

Run Global Search
    [Documentation]    Wyniki są czyszczone przed zapytaniem, żeby oczekiwanie nie zakończyło się na odpowiedzi poprzedniego wiersza.
    [Arguments]    ${query}
    Execute Javascript    document.getElementById('globalSearchModalResults').innerHTML = '';
    Type Into Field    ${SEARCH_INPUT}    ${query}
    Click Button    ${SEARCH_BUTTON}
    Wait For Ajax To Finish
    Wait Until Page Contains Element    css:#globalSearchModalResults > *

Get Search Result Texts
    ${elements}=    Get WebElements    ${SEARCH_RESULT_ITEMS}
    ${texts}=    Create List
    FOR    ${element}    IN    @{elements}
        ${text}=    Get Text    ${element}
        Append To List    ${texts}    ${text.strip()}
    END
    RETURN    ${texts}
