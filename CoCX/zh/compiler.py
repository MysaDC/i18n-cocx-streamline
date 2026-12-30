import subprocess
def compile_as3(src,sdk,output):
 lib=sdk/'frameworks'
 jar=sdk/'lib/mxmlc.jar'
 if not jar.is_file():raise RuntimeError('Flex SDK 根目录下没有 lib/mxmlc.jar')
 call=['java','-Xmx3600M','-Dsun.io.useCanonCaches=false','-Dfile.encoding=UTF-8','-Dflexlib='+str(lib),'-jar',str(jar),'-load-config='+str(lib/'flex-config.xml'),'-source-path=classes','-external-library-path='+str(lib/'libs/air/airglobal.swc'),'-library-path='+','.join(str(lib/i) for i in ('libs/mx','libs','locale/en_US')),'-static-link-runtime-shared-libraries=true','-compiler.show-actionscript-warnings=false','-compiler.warn-no-constructor=false','-define=CONFIG::release,false','-define=CONFIG::debug,true','-define=CONFIG::AIR,false','-define=CONFIG::STANDALONE,true','-use-network=false','-swf-version=14','-optimize=false','-output='+str(output),'classes/classes/CoC.as']
 subprocess.run(call,cwd=src,check=True)
