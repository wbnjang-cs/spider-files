from utils.utils import SafeFileName
import pytest

@pytest.mark.parametrize("input, expected", 
                        [("../evil.txt", "evil.txt"),
                         ("..\\evil.txt", "evil.txt"),
                         (".gitignore", ".gitignore"),
                         ("my..file.txt", "my..file.txt"),
                         ("report.txt", "report.txt"),
                         ("my file.txt", "my file.txt"),
                         ("문서.txt", "문서.txt")
                         ])
def test_SafeFileName(input, expected):
    assert SafeFileName(input) == expected


@pytest.mark.parametrize("inputted_name", 
                         ["",
                          "/",
                          ".",
                          "..",
                          "dir/..",
                          "dir\\..",
                          "notes.txt:hidden",
                          "my:file.txt",
                          "myfile?.txt",
                          "myfile>.txt",
                          "myfile<.txt",
                          "myfile|.txt",
                          "myfile*.txt",
                          'myfile".txt',
                          "line\nbreak.txt",
                          "myfile.txt ",
                          "myfile.txt."])
def test_SafeFileName_ValueError(inputted_name):
    with pytest.raises(ValueError, match ="Invalid file name"):
        SafeFileName(inputted_name)