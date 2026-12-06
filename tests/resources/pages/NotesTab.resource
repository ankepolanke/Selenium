*** Settings ***
Documentation       Page Object: zakładka „Notes” pojazdu i modal „Add New Note”.
Resource            ../common.resource


*** Variables ***
${NOTE_MODAL_ID}            noteModal
${NOTE_ADD_BUTTON}          xpath://div[@id='notes-tab-pane']//button[normalize-space()='Add Note']
${NOTE_DESCRIPTION}         css:#noteModal #noteDescription
${NOTE_TEXT}                css:#noteModal #noteTextArea
${NOTE_SAVE_BUTTON}         xpath://div[@id='noteModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Add New Note']
${NOTE_COLUMN_LENGTH}       25


*** Keywords ***
Add Note Via Ui
    [Arguments]    ${description}    ${text}
    Click Button    ${NOTE_ADD_BUTTON}
    Wait Until Modal Is Open    ${NOTE_MODAL_ID}
    Type Into Field    ${NOTE_DESCRIPTION}    ${description}
    Type Into Field    ${NOTE_TEXT}    ${text}
    Click Button    ${NOTE_SAVE_BUTTON}
    Wait Until Modal Is Closed    ${NOTE_MODAL_ID}
    Wait Until Element Is Visible    ${NOTE_ADD_BUTTON}

Note Should Be Displayed Literally
    [Documentation]    Opis wyświetlany dosłownie (znaki narodowe, „&”, cudzysłowy nie są interpretowane jako HTML);
    ...    treść w kolumnie „Note” może być skrócona przez aplikację do 25 znaków z wielokropkiem.
    [Arguments]    ${description}    ${text}
    ${row}=    Set Variable    xpath://div[@id='notes-tab-pane']//tbody/tr[@data-rowid][td[@data-column='description' and normalize-space()='${description}']]
    Wait Until Page Contains Element    ${row}
    ${note_cell}=    Get Text    ${row}/td[@data-column='notes']
    ${length}=    Get Length    ${text}
    IF    ${length} > ${NOTE_COLUMN_LENGTH}
        ${expected_prefix}=    Get Substring    ${text}    0    ${NOTE_COLUMN_LENGTH}
        Should Start With    ${note_cell}    ${expected_prefix}
    ELSE
        Should Be Equal As Strings    ${note_cell}    ${text}
    END
